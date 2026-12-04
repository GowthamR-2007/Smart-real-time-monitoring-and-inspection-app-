"""Alert, Notification, and SystemSetting models."""

from app.extensions import db
from app.models.base import TimestampMixin


class Alert(TimestampMixin, db.Model):
    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    severity = db.Column(
        db.String(24), nullable=False, default="High", index=True
    )  # Low, Medium, High, Critical
    alert_type = db.Column(
        db.String(48), nullable=False, index=True
    )  # THRESHOLD_BREACH, EQUIPMENT_CRITICAL, INSPECTION_FAILED, INSPECTION_OVERDUE, ISSUE_CRITICAL
    location_id = db.Column(
        db.Integer,
        db.ForeignKey("locations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    asset_id = db.Column(
        db.Integer,
        db.ForeignKey("assets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    inspection_id = db.Column(
        db.Integer,
        db.ForeignKey("inspections.id", ondelete="SET NULL"),
        nullable=True,
    )
    issue_id = db.Column(
        db.Integer,
        db.ForeignKey("issues.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_acknowledged = db.Column(db.Boolean, nullable=False, default=False, index=True)
    acknowledged_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    acknowledged_at = db.Column(db.DateTime(timezone=True), nullable=True)
    is_simulated_source = db.Column(db.Boolean, nullable=False, default=False)

    location = db.relationship("Location", back_populates="alerts")
    asset = db.relationship("Asset", back_populates="alerts")
    acknowledger = db.relationship("User", foreign_keys=[acknowledged_by])
    notifications = db.relationship(
        "Notification", back_populates="alert", cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "severity": self.severity,
            "alert_type": self.alert_type,
            "location_id": self.location_id,
            "location_name": self.location.name if self.location else None,
            "asset_id": self.asset_id,
            "asset_name": self.asset.name if self.asset else None,
            "inspection_id": self.inspection_id,
            "issue_id": self.issue_id,
            "is_acknowledged": self.is_acknowledged,
            "acknowledged_by": self.acknowledged_by,
            "acknowledged_by_name": self.acknowledger.full_name
            if self.acknowledger
            else None,
            "acknowledged_at": self.acknowledged_at.isoformat()
            if self.acknowledged_at
            else None,
            "is_simulated_source": self.is_simulated_source,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Notification(TimestampMixin, db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    alert_id = db.Column(
        db.Integer,
        db.ForeignKey("alerts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(24), nullable=False, default="High")
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    read_at = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", back_populates="notifications")
    alert = db.relationship("Alert", back_populates="notifications")

    __table_args__ = (
        db.UniqueConstraint("user_id", "alert_id", name="uq_user_alert_notification"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "alert_id": self.alert_id,
            "title": self.title,
            "message": self.message,
            "severity": self.severity,
            "is_read": self.is_read,
            "read_at": self.read_at.isoformat() if self.read_at else None,
            "is_acknowledged": self.alert.is_acknowledged if self.alert else False,
            "is_simulated_source": (
                self.alert.is_simulated_source if self.alert else False
            ),
            "location_name": (
                self.alert.location.name
                if self.alert and self.alert.location
                else None
            ),
            "asset_name": (
                self.alert.asset.name if self.alert and self.alert.asset else None
            ),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SystemSetting(TimestampMixin, db.Model):
    __tablename__ = "system_settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), unique=True, nullable=False, index=True)
    value = db.Column(db.String(255), nullable=False)
    description = db.Column(db.String(255), nullable=True)

    def to_dict(self):
        return {
            "key": self.key,
            "value": self.value,
            "description": self.description,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
