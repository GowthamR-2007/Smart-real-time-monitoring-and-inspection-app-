"""Real-time monitoring, ingestion, simulation, and threshold API routes."""

from datetime import datetime, timedelta, timezone
from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import verify_jwt_in_request
from app.auth.decorators import get_current_user, role_required
from app.extensions import db
from app.models import Asset, MonitoringReading, MonitoringThreshold, SystemSetting
from app.services.sensor_simulator import (
    MQTTAdapter,
    ingest_sensor_reading,
    sensor_simulator,
)

monitoring_bp = Blueprint("monitoring", __name__, url_prefix="/api")


@monitoring_bp.get("/monitoring/live")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def get_live_monitoring():
    """Return latest reading per active asset plus simulator/MQTT status."""
    location_id = request.args.get("location_id", type=int)
    status_filter = request.args.get("status")

    sim_setting = SystemSetting.query.filter_by(key="simulator_enabled").first()
    sim_enabled = (
        sim_setting.value.lower() == "true"
        if sim_setting
        else current_app.config.get("ENABLE_SENSOR_SIMULATOR", True)
    )

    # In serverless mode (e.g., Vercel), advance simulation inline on poll intervals
    if current_app.config.get("IS_VERCEL") and sim_enabled:
        interval_setting = SystemSetting.query.filter_by(
            key="simulator_interval_seconds"
        ).first()
        try:
            interval_sec = max(
                2,
                int(
                    interval_setting.value
                    if interval_setting
                    else current_app.config.get("SIMULATOR_INTERVAL_SECONDS", 5)
                ),
            )
        except (TypeError, ValueError):
            interval_sec = 5

        newest = MonitoringReading.query.order_by(
            MonitoringReading.recorded_at.desc()
        ).first()
        now = datetime.now(timezone.utc)
        if not newest or (now - newest.recorded_at.replace(tzinfo=timezone.utc) if newest.recorded_at.tzinfo is None else now - newest.recorded_at) >= timedelta(seconds=interval_sec):
            sensor_simulator.generate_single_cycle(force_spike=False)

    asset_query = Asset.query.filter_by(is_active=True)
    if location_id:
        asset_query = asset_query.filter_by(location_id=location_id)
    assets = asset_query.order_by(Asset.id.asc()).all()

    points = []
    for asset in assets:
        latest = (
            MonitoringReading.query.filter_by(asset_id=asset.id)
            .order_by(MonitoringReading.recorded_at.desc())
            .first()
        )
        if latest:
            item = latest.to_dict()
        else:
            item = {
                "id": None,
                "asset_id": asset.id,
                "asset_name": asset.name,
                "asset_tag": asset.asset_tag,
                "location_id": asset.location_id,
                "location_name": asset.location.name if asset.location else None,
                "temperature": None,
                "humidity": None,
                "pressure": None,
                "operational_status": asset.status,
                "alert_status": "Clear",
                "source_type": "SIMULATED",
                "is_simulated": True,
                "recorded_at": None,
            }
        if status_filter and item["operational_status"] != status_filter:
            continue
        item["has_pressure_sensor"] = asset.has_pressure_sensor
        points.append(item)

    mqtt_info = MQTTAdapter(current_app).describe_status()

    return (
        jsonify(
            {
                "points": points,
                "simulator_enabled": sim_enabled,
                "data_disclaimer": "DEMO / SIMULATED DATA active when physical IoT sensors are not connected.",
                "iot_adapter": mqtt_info,
            }
        ),
        200,
    )


@monitoring_bp.get("/monitoring/history")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def get_monitoring_history():
    asset_id = request.args.get("asset_id", type=int)
    limit = min(request.args.get("limit", default=60, type=int), 300)
    query = MonitoringReading.query
    if asset_id:
        query = query.filter_by(asset_id=asset_id)
    readings = query.order_by(MonitoringReading.recorded_at.desc()).limit(limit).all()
    return jsonify({"readings": [r.to_dict() for r in reversed(readings)]}), 200


@monitoring_bp.post("/monitoring/ingest")
def ingest_reading():
    """Ingest external IoT reading via API key (IoT gateway) or authenticated ADMIN."""
    api_key = request.headers.get("X-IoT-API-Key")
    configured_key = current_app.config.get("IOT_INGEST_API_KEY", "")
    authorized = bool(configured_key and api_key == configured_key)

    if not authorized:
        verify_jwt_in_request()
        user = get_current_user()
        if not user or not user.is_active or user.role_name not in {"ADMIN", "INSPECTOR"}:
            return jsonify({"error": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    asset = None
    if data.get("asset_id"):
        asset = db.session.get(Asset, int(data["asset_id"]))
    elif data.get("asset_tag"):
        asset = Asset.query.filter_by(asset_tag=data["asset_tag"].strip().upper()).first()

    if not asset:
        return jsonify({"error": "Valid asset_id or asset_tag is required"}), 404

    if data.get("temperature") is None or data.get("humidity") is None:
        return jsonify({"error": "temperature and humidity are required"}), 400

    reading, alert = ingest_sensor_reading(
        asset=asset,
        temperature=float(data["temperature"]),
        humidity=float(data["humidity"]),
        pressure=float(data["pressure"]) if data.get("pressure") is not None else None,
        source_type=(data.get("source_type") or "API").upper(),
        is_simulated=bool(data.get("is_simulated", False)),
    )
    return (
        jsonify(
            {
                "reading": reading.to_dict(),
                "alert_triggered": alert.to_dict() if alert else None,
            }
        ),
        201,
    )


@monitoring_bp.post("/monitoring/simulate-cycle")
@role_required("ADMIN", "INSPECTOR")
def trigger_simulation_cycle():
    """Manually trigger one DEMO/SIMULATED sensor cycle (supports force_spike=true for demoing alerts)."""
    data = request.get_json(silent=True) or {}
    force_spike = bool(data.get("force_spike", False))
    readings = sensor_simulator.generate_single_cycle(force_spike=force_spike)
    return (
        jsonify(
            {
                "message": "Simulated telemetry cycle generated (DEMO / SIMULATED DATA)",
                "count": len(readings),
                "readings": readings,
            }
        ),
        201,
    )


@monitoring_bp.get("/thresholds")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_thresholds():
    thresholds = MonitoringThreshold.query.order_by(MonitoringThreshold.id.asc()).all()
    return jsonify({"thresholds": [t.to_dict() for t in thresholds]}), 200


@monitoring_bp.post("/thresholds")
@role_required("ADMIN")
def upsert_threshold():
    data = request.get_json(silent=True) or {}
    asset_id = data.get("asset_id")
    if asset_id is not None and asset_id != "":
        asset_id = int(asset_id)
        if not db.session.get(Asset, asset_id):
            return jsonify({"error": "Asset not found"}), 404
    else:
        asset_id = None

    threshold = MonitoringThreshold.query.filter_by(asset_id=asset_id).first()
    if not threshold:
        threshold = MonitoringThreshold(asset_id=asset_id)
        db.session.add(threshold)

    numeric_fields = [
        "temp_min",
        "temp_max",
        "temp_critical_max",
        "humidity_min",
        "humidity_max",
        "humidity_critical_max",
        "pressure_min",
        "pressure_max",
        "pressure_critical_max",
    ]
    for field in numeric_fields:
        if field in data and data[field] not in (None, ""):
            setattr(threshold, field, float(data[field]))

    if threshold.temp_min >= threshold.temp_max or threshold.temp_max > threshold.temp_critical_max:
        return jsonify({"error": "Invalid temperature threshold ordering"}), 400
    if threshold.humidity_min >= threshold.humidity_max or threshold.humidity_max > threshold.humidity_critical_max:
        return jsonify({"error": "Invalid humidity threshold ordering"}), 400

    threshold.is_active = bool(data.get("is_active", True))
    db.session.commit()
    return jsonify({"threshold": threshold.to_dict()}), 200


@monitoring_bp.put("/thresholds/<int:threshold_id>")
@role_required("ADMIN")
def update_threshold(threshold_id: int):
    threshold = db.session.get(MonitoringThreshold, threshold_id)
    if not threshold:
        return jsonify({"error": "Threshold not found"}), 404
    data = request.get_json(silent=True) or {}
    for field in (
        "temp_min",
        "temp_max",
        "temp_critical_max",
        "humidity_min",
        "humidity_max",
        "humidity_critical_max",
        "pressure_min",
        "pressure_max",
        "pressure_critical_max",
    ):
        if field in data and data[field] not in (None, ""):
            setattr(threshold, field, float(data[field]))
    if "is_active" in data:
        threshold.is_active = bool(data["is_active"])
    db.session.commit()
    return jsonify({"threshold": threshold.to_dict()}), 200
