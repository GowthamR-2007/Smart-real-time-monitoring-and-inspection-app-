"""InspectionTemplate, InspectionChecklistItem, Inspection, and InspectionResult models."""

from app.extensions import db
from app.models.base import TimestampMixin


class InspectionTemplate(TimestampMixin, db.Model):
    __tablename__ = "inspection_templates"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, default="General Safety")
    description = db.Column(db.Text, nullable=True)
    created_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    creator = db.relationship("User", foreign_keys=[created_by])
    items = db.relationship(
        "InspectionChecklistItem",
        back_populates="template",
        order_by="InspectionChecklistItem.item_order",
        cascade="all, delete-orphan",
    )
    inspections = db.relationship(
        "Inspection", back_populates="template", lazy="dynamic"
    )

    def to_dict(self, include_items: bool = True):
        data = {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "created_by": self.created_by,
            "is_active": self.is_active,
            "item_count": len(self.items),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_items:
            data["items"] = [item.to_dict() for item in self.items]
        return data


class InspectionChecklistItem(TimestampMixin, db.Model):
    __tablename__ = "inspection_checklist_items"

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(
        db.Integer,
        db.ForeignKey("inspection_templates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    item_order = db.Column(db.Integer, nullable=False, default=1)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    is_required = db.Column(db.Boolean, nullable=False, default=True)

    template = db.relationship("InspectionTemplate", back_populates="items")
    results = db.relationship(
        "InspectionResult", back_populates="checklist_item", lazy="dynamic"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "template_id": self.template_id,
            "item_order": self.item_order,
            "title": self.title,
            "description": self.description,
            "is_required": self.is_required,
        }


class Inspection(TimestampMixin, db.Model):
    __tablename__ = "inspections"

    id = db.Column(db.Integer, primary_key=True)
    inspection_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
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
    template_id = db.Column(
        db.Integer,
        db.ForeignKey("inspection_templates.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    inspector_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    created_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    scheduled_date = db.Column(db.Date, nullable=False, index=True)
    priority = db.Column(
        db.String(24), nullable=False, default="Medium", index=True
    )  # Low, Medium, High, Critical
    status = db.Column(
        db.String(32), nullable=False, default="Scheduled", index=True
    )  # Scheduled, In Progress, Completed, Overdue
    overall_remarks = db.Column(db.Text, nullable=True)
    started_at = db.Column(db.DateTime(timezone=True), nullable=True)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    location = db.relationship("Location", back_populates="inspections")
    asset = db.relationship("Asset", back_populates="inspections")
    template = db.relationship("InspectionTemplate", back_populates="inspections")
    inspector = db.relationship(
        "User", foreign_keys=[inspector_id], back_populates="assigned_inspections"
    )
    creator = db.relationship(
        "User", foreign_keys=[created_by], back_populates="created_inspections"
    )
    results = db.relationship(
        "InspectionResult",
        back_populates="inspection",
        cascade="all, delete-orphan",
    )
    issues = db.relationship("Issue", back_populates="inspection", lazy="dynamic")

    def to_dict(self, include_results: bool = False):
        results_list = self.results
        pass_count = sum(1 for r in results_list if r.result == "Pass")
        fail_count = sum(1 for r in results_list if r.result == "Fail")
        na_count = sum(1 for r in results_list if r.result == "Not Applicable")
        answered_count = sum(1 for r in results_list if r.result is not None)
        total_items = len(results_list)
        data = {
            "id": self.id,
            "inspection_code": self.inspection_code,
            "title": self.title,
            "location_id": self.location_id,
            "location_name": self.location.name if self.location else None,
            "asset_id": self.asset_id,
            "asset_name": self.asset.name if self.asset else None,
            "template_id": self.template_id,
            "template_name": self.template.name if self.template else None,
            "inspector_id": self.inspector_id,
            "inspector_name": self.inspector.full_name if self.inspector else None,
            "created_by": self.created_by,
            "scheduled_date": self.scheduled_date.isoformat()
            if self.scheduled_date
            else None,
            "priority": self.priority,
            "status": self.status,
            "overall_remarks": self.overall_remarks,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat()
            if self.completed_at
            else None,
            "summary": {
                "total": total_items,
                "answered": answered_count,
                "pass": pass_count,
                "fail": fail_count,
                "na": na_count,
            },
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_results:
            ordered = sorted(
                results_list,
                key=lambda r: r.checklist_item.item_order if r.checklist_item else 0,
            )
            data["results"] = [r.to_dict() for r in ordered]
        return data


class InspectionResult(TimestampMixin, db.Model):
    __tablename__ = "inspection_results"

    id = db.Column(db.Integer, primary_key=True)
    inspection_id = db.Column(
        db.Integer,
        db.ForeignKey("inspections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    checklist_item_id = db.Column(
        db.Integer,
        db.ForeignKey("inspection_checklist_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    result = db.Column(
        db.String(24), nullable=True
    )  # Pass, Fail, Not Applicable
    remarks = db.Column(db.Text, nullable=True)
    evidence_path = db.Column(db.String(255), nullable=True)
    checked_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    checked_at = db.Column(db.DateTime(timezone=True), nullable=True)

    inspection = db.relationship("Inspection", back_populates="results")
    checklist_item = db.relationship(
        "InspectionChecklistItem", back_populates="results"
    )
    checker = db.relationship("User", foreign_keys=[checked_by])

    __table_args__ = (
        db.UniqueConstraint(
            "inspection_id", "checklist_item_id", name="uq_inspection_checklist_item"
        ),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "inspection_id": self.inspection_id,
            "checklist_item_id": self.checklist_item_id,
            "item_order": self.checklist_item.item_order
            if self.checklist_item
            else None,
            "item_title": self.checklist_item.title if self.checklist_item else None,
            "item_description": self.checklist_item.description
            if self.checklist_item
            else None,
            "is_required": self.checklist_item.is_required
            if self.checklist_item
            else True,
            "result": self.result,
            "remarks": self.remarks,
            "evidence_path": self.evidence_path,
            "checked_by": self.checked_by,
            "checked_at": self.checked_at.isoformat() if self.checked_at else None,
        }
