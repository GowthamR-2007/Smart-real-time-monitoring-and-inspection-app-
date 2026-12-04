"""Inspection Templates and Inspection workflow REST API routes."""

from datetime import date, datetime, timezone
from flask import Blueprint, jsonify, request
from app.auth.decorators import get_current_user, role_required
from app.extensions import db, socketio
from app.models import (
    Asset,
    Inspection,
    InspectionChecklistItem,
    InspectionResult,
    InspectionTemplate,
    Location,
    User,
)
from app.services.alert_service import create_alert_and_notify
from app.services.upload_service import save_uploaded_image

inspections_bp = Blueprint("inspections", __name__, url_prefix="/api")


def _next_inspection_code() -> str:
    year = datetime.now(timezone.utc).year
    count = Inspection.query.count() + 1
    while True:
        candidate = f"INSP-{year}-{count:04d}"
        if not Inspection.query.filter_by(inspection_code=candidate).first():
            return candidate
        count += 1


@inspections_bp.get("/templates")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_templates():
    templates = InspectionTemplate.query.order_by(InspectionTemplate.id.asc()).all()
    return jsonify({"templates": [t.to_dict(include_items=True) for t in templates]}), 200


@inspections_bp.post("/templates")
@role_required("ADMIN")
def create_template():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    items = data.get("items") or []
    if not name:
        return jsonify({"error": "Template name is required"}), 400
    if not items or not isinstance(items, list):
        return jsonify({"error": "At least one checklist item is required"}), 400
    if InspectionTemplate.query.filter_by(name=name).first():
        return jsonify({"error": f"Template '{name}' already exists"}), 409

    user = get_current_user()
    template = InspectionTemplate(
        name=name,
        category=(data.get("category") or "General Safety").strip(),
        description=(data.get("description") or "").strip() or None,
        created_by=user.id if user else None,
        is_active=True,
    )
    db.session.add(template)
    db.session.flush()

    for idx, item in enumerate(items, start=1):
        title = (item.get("title") or "").strip()
        if not title:
            db.session.rollback()
            return jsonify({"error": f"Checklist item #{idx} requires a title"}), 400
        db.session.add(
            InspectionChecklistItem(
                template_id=template.id,
                item_order=idx,
                title=title,
                description=(item.get("description") or "").strip() or None,
                is_required=bool(item.get("is_required", True)),
            )
        )

    db.session.commit()
    return jsonify({"template": template.to_dict(include_items=True)}), 201


@inspections_bp.delete("/templates/<int:template_id>")
@role_required("ADMIN")
def delete_template(template_id: int):
    template = db.session.get(InspectionTemplate, template_id)
    if not template:
        return jsonify({"error": "Template not found"}), 404
    if template.inspections.first():
        return jsonify({"error": "Cannot delete template referenced by existing inspections"}), 409
    db.session.delete(template)
    db.session.commit()
    return jsonify({"message": "Template deleted"}), 200


@inspections_bp.get("/inspections")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_inspections():
    user = get_current_user()
    status = request.args.get("status")
    priority = request.args.get("priority")
    location_id = request.args.get("location_id", type=int)
    inspector_id = request.args.get("inspector_id", type=int)
    assigned_to_me = request.args.get("assigned_to_me", "false").lower() == "true"
    search = (request.args.get("search") or "").strip()

    query = Inspection.query
    if assigned_to_me or (
        user.role_name == "INSPECTOR" and request.args.get("scope") == "mine"
    ):
        query = query.filter(Inspection.inspector_id == user.id)
    elif inspector_id:
        query = query.filter(Inspection.inspector_id == inspector_id)

    if status:
        query = query.filter(Inspection.status == status)
    if priority:
        query = query.filter(Inspection.priority == priority)
    if location_id:
        query = query.filter(Inspection.location_id == location_id)
    if search:
        query = query.filter(
            (Inspection.title.ilike(f"%{search}%"))
            | (Inspection.inspection_code.ilike(f"%{search}%"))
        )

    inspections = query.order_by(Inspection.scheduled_date.desc(), Inspection.id.desc()).all()
    return jsonify({"inspections": [i.to_dict() for i in inspections]}), 200


@inspections_bp.get("/inspections/<int:inspection_id>")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def get_inspection(inspection_id: int):
    insp = db.session.get(Inspection, inspection_id)
    if not insp:
        return jsonify({"error": "Inspection not found"}), 404
    return jsonify({"inspection": insp.to_dict(include_results=True)}), 200


@inspections_bp.post("/inspections")
@role_required("ADMIN")
def create_inspection():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    location_id = data.get("location_id")
    template_id = data.get("template_id")
    inspector_id = data.get("inspector_id")
    scheduled_str = data.get("scheduled_date")

    if not all([title, location_id, template_id, inspector_id, scheduled_str]):
        return (
            jsonify(
                {
                    "error": "title, location_id, template_id, inspector_id, and scheduled_date are required"
                }
            ),
            400,
        )

    loc = db.session.get(Location, int(location_id))
    template = db.session.get(InspectionTemplate, int(template_id))
    inspector = db.session.get(User, int(inspector_id))
    if not loc or not template or not inspector:
        return jsonify({"error": "Invalid location, template, or inspector"}), 404

    asset_id = int(data["asset_id"]) if data.get("asset_id") else None
    if asset_id and not db.session.get(Asset, asset_id):
        return jsonify({"error": "Asset not found"}), 404

    try:
        scheduled_dt = date.fromisoformat(scheduled_str)
    except ValueError:
        return jsonify({"error": "scheduled_date must be YYYY-MM-DD"}), 400

    priority = (data.get("priority") or "Medium").strip()
    if priority not in {"Low", "Medium", "High", "Critical"}:
        return jsonify({"error": "Invalid priority"}), 400

    current = get_current_user()
    insp = Inspection(
        inspection_code=_next_inspection_code(),
        title=title,
        location_id=loc.id,
        asset_id=asset_id,
        template_id=template.id,
        inspector_id=inspector.id,
        created_by=current.id if current else None,
        scheduled_date=scheduled_dt,
        priority=priority,
        status="Scheduled",
        overall_remarks=(data.get("overall_remarks") or "").strip() or None,
    )
    db.session.add(insp)
    db.session.flush()

    for item in template.items:
        db.session.add(
            InspectionResult(
                inspection_id=insp.id,
                checklist_item_id=item.id,
                result=None,
            )
        )

    db.session.commit()
    try:
        socketio.emit("inspection:updated", insp.to_dict(), namespace="/")
    except Exception:
        pass
    return jsonify({"inspection": insp.to_dict(include_results=True)}), 201


def _can_execute_inspection(user: User, insp: Inspection) -> bool:
    if user.role_name == "ADMIN":
        return True
    if user.role_name == "INSPECTOR" and insp.inspector_id == user.id:
        return True
    return False


@inspections_bp.post("/inspections/<int:inspection_id>/start")
@role_required("ADMIN", "INSPECTOR")
def start_inspection(inspection_id: int):
    insp = db.session.get(Inspection, inspection_id)
    if not insp:
        return jsonify({"error": "Inspection not found"}), 404
    user = get_current_user()
    if not _can_execute_inspection(user, insp):
        return jsonify({"error": "Forbidden: inspection is assigned to another inspector"}), 403
    if insp.status == "Completed":
        return jsonify({"error": "Completed inspections cannot be restarted"}), 400

    insp.status = "In Progress"
    if not insp.started_at:
        insp.started_at = datetime.now(timezone.utc)
    db.session.commit()
    try:
        socketio.emit("inspection:updated", insp.to_dict(), namespace="/")
    except Exception:
        pass
    return jsonify({"inspection": insp.to_dict(include_results=True)}), 200


def _apply_checklist_updates(insp: Inspection, results_payload: list, user: User, completing: bool):
    allowed_values = {"Pass", "Fail", "Not Applicable"}
    by_id = {r.id: r for r in insp.results}
    by_item = {r.checklist_item_id: r for r in insp.results}

    for entry in results_payload:
        target = None
        if entry.get("id") and int(entry["id"]) in by_id:
            target = by_id[int(entry["id"])]
        elif entry.get("checklist_item_id") and int(entry["checklist_item_id"]) in by_item:
            target = by_item[int(entry["checklist_item_id"])]
        if not target:
            continue

        val = entry.get("result")
        remarks = (entry.get("remarks") or "").strip() or None
        if val is not None and val != "":
            if val not in allowed_values:
                raise ValueError(f"Invalid checklist result '{val}'")
            if val == "Fail" and not remarks:
                item_title = target.checklist_item.title if target.checklist_item else f"Item #{target.id}"
                raise ValueError(f"Remark is required when marking '{item_title}' as Fail")
            target.result = val
            target.checked_by = user.id
            target.checked_at = datetime.now(timezone.utc)
        target.remarks = remarks

    if completing:
        for res in insp.results:
            is_req = res.checklist_item.is_required if res.checklist_item else True
            if is_req and not res.result:
                item_title = res.checklist_item.title if res.checklist_item else f"Item #{res.id}"
                raise ValueError(f"Required checklist item '{item_title}' must be completed")
            if res.result == "Fail" and not (res.remarks and res.remarks.strip()):
                item_title = res.checklist_item.title if res.checklist_item else f"Item #{res.id}"
                raise ValueError(f"Remark is required for failed item '{item_title}'")


@inspections_bp.put("/inspections/<int:inspection_id>/save")
@role_required("ADMIN", "INSPECTOR")
def save_inspection_progress(inspection_id: int):
    insp = db.session.get(Inspection, inspection_id)
    if not insp:
        return jsonify({"error": "Inspection not found"}), 404
    user = get_current_user()
    if not _can_execute_inspection(user, insp):
        return jsonify({"error": "Forbidden: inspection is assigned to another inspector"}), 403
    if insp.status == "Completed":
        return jsonify({"error": "Cannot modify a completed inspection"}), 400

    data = request.get_json(silent=True) or {}
    try:
        _apply_checklist_updates(insp, data.get("results") or [], user, completing=False)
    except ValueError as exc:
        db.session.rollback()
        return jsonify({"error": str(exc)}), 400

    if "overall_remarks" in data:
        insp.overall_remarks = (data.get("overall_remarks") or "").strip() or None
    if insp.status == "Scheduled":
        insp.status = "In Progress"
        insp.started_at = insp.started_at or datetime.now(timezone.utc)

    db.session.commit()
    try:
        socketio.emit("inspection:updated", insp.to_dict(), namespace="/")
    except Exception:
        pass
    return jsonify({"inspection": insp.to_dict(include_results=True)}), 200


@inspections_bp.post("/inspections/<int:inspection_id>/complete")
@role_required("ADMIN", "INSPECTOR")
def complete_inspection(inspection_id: int):
    insp = db.session.get(Inspection, inspection_id)
    if not insp:
        return jsonify({"error": "Inspection not found"}), 404
    user = get_current_user()
    if not _can_execute_inspection(user, insp):
        return jsonify({"error": "Forbidden: inspection is assigned to another inspector"}), 403
    if insp.status == "Completed":
        return jsonify({"error": "Inspection is already completed"}), 400

    data = request.get_json(silent=True) or {}
    try:
        _apply_checklist_updates(insp, data.get("results") or [], user, completing=True)
    except ValueError as exc:
        db.session.rollback()
        return jsonify({"error": str(exc)}), 400

    if "overall_remarks" in data:
        insp.overall_remarks = (data.get("overall_remarks") or "").strip() or None

    now = datetime.now(timezone.utc)
    insp.started_at = insp.started_at or now
    insp.completed_at = now
    insp.status = "Completed"
    db.session.commit()

    failed_items = [r for r in insp.results if r.result == "Fail"]
    for failed in failed_items:
        item_title = failed.checklist_item.title if failed.checklist_item else "Checklist Item"
        create_alert_and_notify(
            title=f"Failed Checklist Item in {insp.inspection_code}",
            description=f"'{item_title}' failed at {insp.location.name if insp.location else 'facility'}: {failed.remarks}",
            severity="High",
            alert_type="INSPECTION_FAILED",
            location_id=insp.location_id,
            asset_id=insp.asset_id,
            inspection_id=insp.id,
            commit=True,
        )

    try:
        socketio.emit("inspection:updated", insp.to_dict(), namespace="/")
    except Exception:
        pass
    return jsonify({"inspection": insp.to_dict(include_results=True)}), 200


@inspections_bp.post("/inspections/<int:inspection_id>/results/<int:result_id>/upload")
@role_required("ADMIN", "INSPECTOR")
def upload_result_evidence(inspection_id: int, result_id: int):
    insp = db.session.get(Inspection, inspection_id)
    if not insp:
        return jsonify({"error": "Inspection not found"}), 404
    user = get_current_user()
    if not _can_execute_inspection(user, insp):
        return jsonify({"error": "Forbidden"}), 403

    res = InspectionResult.query.filter_by(
        id=result_id, inspection_id=inspection_id
    ).first()
    if not res:
        return jsonify({"error": "Checklist result not found"}), 404

    file = request.files.get("file")
    try:
        rel_path = save_uploaded_image(file, subfolder="inspections")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    res.evidence_path = rel_path
    db.session.commit()
    return jsonify({"result": res.to_dict(), "evidence_path": rel_path}), 200
