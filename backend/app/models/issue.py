"""Issue and IssueHistory models."""

from datetime import date
from app.extensions import db
from app.models.base import TimestampMixin, utc_now


class Issue(TimestampMixin, db.Model):
    __tablename__ = "issues"

    id = db.Column(db.Integer, primary_key=True)
    issue_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(
        db.String(80), nullable=False, default="Equipment Defect", index=True
    )
    severity = db.Column(
        db.String(24), nullable=False, default="Medium", index=True
    )  # Low, Medium, High, Critical
    status = db.Column(
        db.String(24), nullable=False, default="Open", index=True
    )  # Open, Assigned, In Progress, Resolved, Closed
    location_id = db.Column(
        db.Integer,
        db.ForeignKey("locations.id", ondelete="RESTRICT"),
        nullable=False,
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
        index=True,
    )
    reported_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    assigned_to = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    due_date = db.Column(db.Date, nullable=True, index=True)
    attachment_path = db.Column(db.String(255), nullable=True)
    resolved_at = db.Column(db.DateTime(timezone=True), nullable=True)

    location = db.relationship("Location", back_populates="issues")
    asset = db.relationship("Asset", back_populates="issues")
    inspection = db.relationship("Inspection", back_populates="issues")
    reporter = db.relationship(
        "User", foreign_keys=[reported_by], back_populates="reported_issues"
    )
    assignee = db.relationship(
        "User", foreign_keys=[assigned_to], back_populates="assigned_issues"
    )
    history = db.relationship(
        "IssueHistory",
        back_populates="issue",
        order_by="IssueHistory.changed_at.desc()",
        cascade="all, delete-orphan",
    )

    @property
    def is_overdue(self) -> bool:
        if not self.due_date:
            return False
        if self.status in {"Resolved", "Closed"}:
            return False
        return self.due_date < date.today()

    def to_dict(self, include_history: bool = False):
        data = {
            "id": self.id,
            "issue_code": self.issue_code,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "severity": self.severity,
            "status": self.status,
            "location_id": self.location_id,
            "location_name": self.location.name if self.location else None,
            "asset_id": self.asset_id,
            "asset_name": self.asset.name if self.asset else None,
            "inspection_id": self.inspection_id,
            "inspection_code": self.inspection.inspection_code
            if self.inspection
            else None,
            "reported_by": self.reported_by,
            "reporter_name": self.reporter.full_name if self.reporter else None,
            "assigned_to": self.assigned_to,
            "assignee_name": self.assignee.full_name if self.assignee else None,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "is_overdue": self.is_overdue,
            "attachment_path": self.attachment_path,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_history:
            data["history"] = [h.to_dict() for h in self.history]
        return data


class IssueHistory(TimestampMixin, db.Model):
    __tablename__ = "issue_history"

    id = db.Column(db.Integer, primary_key=True)
    issue_id = db.Column(
        db.Integer,
        db.ForeignKey("issues.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    changed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    field_changed = db.Column(db.String(64), nullable=False, default="status")
    old_value = db.Column(db.String(255), nullable=True)
    new_value = db.Column(db.String(255), nullable=True)
    comment = db.Column(db.Text, nullable=True)
    changed_at = db.Column(
        db.DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    issue = db.relationship("Issue", back_populates="history")
    changer = db.relationship("User", foreign_keys=[changed_by])

    def to_dict(self):
        return {
            "id": self.id,
            "issue_id": self.issue_id,
            "changed_by": self.changed_by,
            "changed_by_name": self.changer.full_name if self.changer else "System",
            "field_changed": self.field_changed,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "comment": self.comment,
            "changed_at": self.changed_at.isoformat() if self.changed_at else None,
        }
