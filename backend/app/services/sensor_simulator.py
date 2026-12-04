"""Monitoring ingestion pipeline, threshold evaluator, MQTT adapter stub, and DEMO sensor simulator."""

import logging
import random
import threading
import time
from datetime import datetime, timezone
from app.extensions import db, socketio
from app.models import Asset, MonitoringReading, MonitoringThreshold, SystemSetting
from app.services.alert_service import create_alert_and_notify

logger = logging.getLogger(__name__)


def get_effective_threshold(asset_id: int) -> MonitoringThreshold | None:
    """Return asset-specific active threshold or fall back to global default threshold."""
    specific = MonitoringThreshold.query.filter_by(
        asset_id=asset_id, is_active=True
    ).first()
    if specific:
        return specific
    return MonitoringThreshold.query.filter_by(
        asset_id=None, is_active=True
    ).first()


def evaluate_reading_against_threshold(
    asset: Asset,
    temperature: float,
    humidity: float,
    pressure: float | None,
    threshold: MonitoringThreshold | None,
) -> tuple[str, str, list[str]]:
    """Evaluate reading values against thresholds.

    Returns (operational_status, alert_status, breach_reasons).
    """
    if not threshold:
        return "Normal", "Clear", []

    reasons: list[str] = []
    severity_level = 0  # 0=Normal, 1=Warning, 2=Critical

    if temperature >= threshold.temp_critical_max:
        severity_level = max(severity_level, 2)
        reasons.append(
            f"Temperature {temperature:.1f}°C exceeded critical limit ({threshold.temp_critical_max:.1f}°C)"
        )
    elif temperature > threshold.temp_max or temperature < threshold.temp_min:
        severity_level = max(severity_level, 1)
        reasons.append(
            f"Temperature {temperature:.1f}°C outside safe range ({threshold.temp_min:.1f}-{threshold.temp_max:.1f}°C)"
        )

    if humidity >= threshold.humidity_critical_max:
        severity_level = max(severity_level, 2)
        reasons.append(
            f"Humidity {humidity:.1f}% exceeded critical limit ({threshold.humidity_critical_max:.1f}%)"
        )
    elif humidity > threshold.humidity_max or humidity < threshold.humidity_min:
        severity_level = max(severity_level, 1)
        reasons.append(
            f"Humidity {humidity:.1f}% outside safe range ({threshold.humidity_min:.1f}-{threshold.humidity_max:.1f}%)"
        )

    if pressure is not None and threshold.pressure_max is not None:
        if (
            threshold.pressure_critical_max is not None
            and pressure >= threshold.pressure_critical_max
        ):
            severity_level = max(severity_level, 2)
            reasons.append(
                f"Pressure {pressure:.1f} kPa exceeded critical limit ({threshold.pressure_critical_max:.1f} kPa)"
            )
        elif (
            pressure > threshold.pressure_max
            or (threshold.pressure_min is not None and pressure < threshold.pressure_min)
        ):
            severity_level = max(severity_level, 1)
            reasons.append(
                f"Pressure {pressure:.1f} kPa outside safe range ({threshold.pressure_min:.1f}-{threshold.pressure_max:.1f} kPa)"
            )

    if severity_level == 2:
        return "Critical", "Critical", reasons
    if severity_level == 1:
        return "Warning", "Warning", reasons
    return "Normal", "Clear", []


def ingest_sensor_reading(
    *,
    asset: Asset,
    temperature: float,
    humidity: float,
    pressure: float | None = None,
    source_type: str = "API",
    is_simulated: bool = False,
) -> tuple[MonitoringReading, object | None]:
    """Unified ingestion service used by Simulator, REST API, and future MQTT Adapter."""
    threshold = get_effective_threshold(asset.id)
    op_status, alert_status, reasons = evaluate_reading_against_threshold(
        asset, temperature, humidity, pressure, threshold
    )

    reading = MonitoringReading(
        asset_id=asset.id,
        temperature=round(float(temperature), 2),
        humidity=round(float(humidity), 2),
        pressure=round(float(pressure), 2) if pressure is not None else None,
        operational_status=op_status,
        alert_status=alert_status,
        source_type=source_type,
        is_simulated=is_simulated,
        recorded_at=datetime.now(timezone.utc),
    )
    db.session.add(reading)

    # Sync asset operational status
    asset.status = "Operational" if op_status == "Normal" else op_status
    db.session.commit()

    created_alert = None
    if reasons:
        severity = "Critical" if op_status == "Critical" else "High"
        alert_type = (
            "EQUIPMENT_CRITICAL" if op_status == "Critical" else "THRESHOLD_BREACH"
        )
        prefix = "[DEMO/SIMULATED] " if is_simulated else ""
        created_alert = create_alert_and_notify(
            title=f"{prefix}{op_status} Reading on {asset.name} ({asset.asset_tag})",
            description="; ".join(reasons),
            severity=severity,
            alert_type=alert_type,
            location_id=asset.location_id,
            asset_id=asset.id,
            is_simulated_source=is_simulated,
            commit=True,
        )

    payload = reading.to_dict()
    try:
        socketio.emit("monitoring:reading", payload, namespace="/")
    except Exception:
        pass

    return reading, created_alert


class MQTTAdapter:
    """Integration adapter stub for external physical IoT MQTT brokers.

    To connect physical sensors in production:
    1. Install paho-mqtt and configure MQTT_ENABLED=true, MQTT_BROKER_HOST, MQTT_BROKER_PORT.
    2. Subscribe to MQTT_TOPIC_PREFIX (e.g., smartmonitor/sensors/<asset_tag>).
    3. Forward incoming JSON payloads to `ingest_sensor_reading(..., source_type='MQTT', is_simulated=False)`.
    """

    def __init__(self, app=None):
        self.app = app
        self.connected = False

    def describe_status(self) -> dict:
        return {
            "mqtt_enabled": bool(self.app.config.get("MQTT_ENABLED", False))
            if self.app
            else False,
            "broker_host": self.app.config.get("MQTT_BROKER_HOST", "localhost")
            if self.app
            else "localhost",
            "broker_port": self.app.config.get("MQTT_BROKER_PORT", 1883)
            if self.app
            else 1883,
            "topic_prefix": self.app.config.get(
                "MQTT_TOPIC_PREFIX", "smartmonitor/sensors/#"
            )
            if self.app
            else "smartmonitor/sensors/#",
            "connected": self.connected,
            "ingest_endpoint": "/api/monitoring/ingest",
        }


class SensorSimulatorService:
    """Background service generating realistic DEMO/SIMULATED readings when no IoT hardware is attached."""

    def __init__(self):
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._app = None
        self._state: dict[int, dict[str, float]] = {}

    def start(self, app):
        if self._thread and self._thread.is_alive():
            return
        self._app = app
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop, name="DemoSensorSimulator", daemon=True
        )
        self._thread.start()
        logger.info("DEMO/SIMULATED sensor service started.")

    def stop(self):
        self._stop_event.set()

    def _is_enabled_in_db(self) -> bool:
        setting = SystemSetting.query.filter_by(key="simulator_enabled").first()
        if setting is not None:
            return setting.value.strip().lower() in {"true", "1", "yes", "on"}
        return bool(self._app.config.get("ENABLE_SENSOR_SIMULATOR", True))

    def _interval_seconds(self) -> int:
        setting = SystemSetting.query.filter_by(key="simulator_interval_seconds").first()
        if setting is not None:
            try:
                return max(2, int(setting.value))
            except ValueError:
                pass
        return int(self._app.config.get("SIMULATOR_INTERVAL_SECONDS", 5))

    def generate_single_cycle(self, force_spike: bool = False) -> list[dict]:
        """Generate one round of simulated readings for all active assets."""
        assets = Asset.query.filter_by(is_active=True).all()
        emitted = []
        for idx, asset in enumerate(assets):
            state = self._state.setdefault(
                asset.id,
                {
                    "temp": 22.0 + (idx % 5) * 1.8,
                    "humidity": 46.0 + (idx % 4) * 3.5,
                    "pressure": 101.3 + (idx % 3) * 0.8,
                },
            )
            # Smooth random walk with occasional threshold spike for live demonstration
            spike = force_spike or (random.random() < 0.06)
            if spike:
                state["temp"] = random.choice([37.5, 43.2])
                state["humidity"] = random.uniform(76.0, 86.5)
                state["pressure"] = random.uniform(111.0, 121.5)
            else:
                # Mean-revert gently toward healthy operating band
                state["temp"] += (23.5 - state["temp"]) * 0.25 + random.uniform(-0.8, 0.8)
                state["humidity"] += (48.0 - state["humidity"]) * 0.25 + random.uniform(
                    -1.8, 1.8
                )
                state["pressure"] += (101.5 - state["pressure"]) * 0.25 + random.uniform(
                    -0.7, 0.7
                )

            pressure_val = state["pressure"] if asset.has_pressure_sensor else None
            reading, _ = ingest_sensor_reading(
                asset=asset,
                temperature=state["temp"],
                humidity=state["humidity"],
                pressure=pressure_val,
                source_type="SIMULATED",
                is_simulated=True,
            )
            emitted.append(reading.to_dict())
        return emitted

    def _run_loop(self):
        # Short initial delay so Flask startup finishes cleanly
        time.sleep(2)
        while not self._stop_event.is_set():
            interval = 5
            try:
                with self._app.app_context():
                    interval = self._interval_seconds()
                    if self._is_enabled_in_db():
                        self.generate_single_cycle()
            except Exception as exc:
                logger.warning("Sensor simulator cycle skipped: %s", exc)
            self._stop_event.wait(interval)


sensor_simulator = SensorSimulatorService()
