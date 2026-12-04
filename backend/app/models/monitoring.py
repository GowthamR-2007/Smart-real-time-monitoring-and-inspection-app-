"""MonitoringReading and MonitoringThreshold models."""

from app.extensions import db
from app.models.base import TimestampMixin, utc_now


class MonitoringReading(TimestampMixin, db.Model):
    __tablename__ = "monitoring_readings"

    id = db.Column(db.Integer, primary_key=True)
    asset_id = db.Column(
        db.Integer,
        db.ForeignKey("assets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    temperature = db.Column(db.Float, nullable=False)
    humidity = db.Column(db.Float, nullable=False)
    pressure = db.Column(db.Float, nullable=True)
    operational_status = db.Column(
        db.String(32), nullable=False, default="Normal", index=True
    )  # Normal, Warning, Critical
    alert_status = db.Column(
        db.String(32), nullable=False, default="Clear"
    )  # Clear, Warning, Critical
    source_type = db.Column(
        db.String(24), nullable=False, default="SIMULATED"
    )  # SIMULATED, API, MQTT
    is_simulated = db.Column(db.Boolean, nullable=False, default=True)
    recorded_at = db.Column(
        db.DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    asset = db.relationship("Asset", back_populates="readings")

    __table_args__ = (
        db.Index("ix_monitoring_readings_asset_recorded", "asset_id", "recorded_at"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "asset_id": self.asset_id,
            "asset_name": self.asset.name if self.asset else None,
            "asset_tag": self.asset.asset_tag if self.asset else None,
            "location_id": self.asset.location_id if self.asset else None,
            "location_name": (
                self.asset.location.name
                if self.asset and self.asset.location
                else None
            ),
            "temperature": round(self.temperature, 2),
            "humidity": round(self.humidity, 2),
            "pressure": round(self.pressure, 2) if self.pressure is not None else None,
            "operational_status": self.operational_status,
            "alert_status": self.alert_status,
            "source_type": self.source_type,
            "is_simulated": self.is_simulated,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }


class MonitoringThreshold(TimestampMixin, db.Model):
    __tablename__ = "monitoring_thresholds"

    id = db.Column(db.Integer, primary_key=True)
    asset_id = db.Column(
        db.Integer,
        db.ForeignKey("assets.id", ondelete="CASCADE"),
        nullable=True,
        unique=True,
        index=True,
    )
    temp_min = db.Column(db.Float, nullable=False, default=10.0)
    temp_max = db.Column(db.Float, nullable=False, default=35.0)
    temp_critical_max = db.Column(db.Float, nullable=False, default=42.0)
    humidity_min = db.Column(db.Float, nullable=False, default=20.0)
    humidity_max = db.Column(db.Float, nullable=False, default=75.0)
    humidity_critical_max = db.Column(db.Float, nullable=False, default=85.0)
    pressure_min = db.Column(db.Float, nullable=True, default=95.0)
    pressure_max = db.Column(db.Float, nullable=True, default=110.0)
    pressure_critical_max = db.Column(db.Float, nullable=True, default=120.0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    asset = db.relationship("Asset", back_populates="threshold")

    def to_dict(self):
        return {
            "id": self.id,
            "asset_id": self.asset_id,
            "asset_name": self.asset.name if self.asset else "Global Default",
            "temp_min": self.temp_min,
            "temp_max": self.temp_max,
            "temp_critical_max": self.temp_critical_max,
            "humidity_min": self.humidity_min,
            "humidity_max": self.humidity_max,
            "humidity_critical_max": self.humidity_critical_max,
            "pressure_min": self.pressure_min,
            "pressure_max": self.pressure_max,
            "pressure_critical_max": self.pressure_critical_max,
            "is_active": self.is_active,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
