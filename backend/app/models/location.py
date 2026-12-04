"""Location and Asset models."""

from app.extensions import db
from app.models.base import TimestampMixin


class Location(TimestampMixin, db.Model):
    __tablename__ = "locations"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    address = db.Column(db.String(255), nullable=False)
    facility_type = db.Column(db.String(80), nullable=False, default="Facility")
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    status = db.Column(
        db.String(32), nullable=False, default="Active", index=True
    )  # Active, Maintenance, Inactive
    description = db.Column(db.Text, nullable=True)

    assets = db.relationship(
        "Asset",
        back_populates="location",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    inspections = db.relationship(
        "Inspection", back_populates="location", lazy="dynamic"
    )
    issues = db.relationship("Issue", back_populates="location", lazy="dynamic")
    alerts = db.relationship("Alert", back_populates="location", lazy="dynamic")

    def to_dict(self, include_assets: bool = False):
        assets_list = self.assets.all()
        critical_count = sum(1 for a in assets_list if a.status == "Critical")
        warning_count = sum(1 for a in assets_list if a.status == "Warning")
        data = {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "address": self.address,
            "facility_type": self.facility_type,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "status": self.status,
            "description": self.description,
            "asset_count": len(assets_list),
            "active_asset_count": sum(1 for a in assets_list if a.is_active),
            "monitoring_health": (
                "Critical"
                if critical_count > 0
                else ("Warning" if warning_count > 0 else "Healthy")
            ),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_assets:
            data["assets"] = [a.to_dict() for a in assets_list]
        return data


class Asset(TimestampMixin, db.Model):
    __tablename__ = "assets"

    id = db.Column(db.Integer, primary_key=True)
    location_id = db.Column(
        db.Integer,
        db.ForeignKey("locations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(150), nullable=False, index=True)
    asset_tag = db.Column(db.String(64), unique=True, nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, default="Equipment")
    model_number = db.Column(db.String(100), nullable=True)
    status = db.Column(
        db.String(32), nullable=False, default="Operational", index=True
    )  # Operational, Warning, Critical, Offline
    has_pressure_sensor = db.Column(db.Boolean, default=True, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False, index=True)

    location = db.relationship("Location", back_populates="assets")
    readings = db.relationship(
        "MonitoringReading",
        back_populates="asset",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    threshold = db.relationship(
        "MonitoringThreshold",
        back_populates="asset",
        uselist=False,
        cascade="all, delete-orphan",
    )
    inspections = db.relationship("Inspection", back_populates="asset", lazy="dynamic")
    issues = db.relationship("Issue", back_populates="asset", lazy="dynamic")
    alerts = db.relationship("Alert", back_populates="asset", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "location_id": self.location_id,
            "location_name": self.location.name if self.location else None,
            "name": self.name,
            "asset_tag": self.asset_tag,
            "category": self.category,
            "model_number": self.model_number,
            "status": self.status,
            "has_pressure_sensor": self.has_pressure_sensor,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
