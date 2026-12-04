"""Issue & Defect tracking REST API routes."""

from datetime import date, datetime, timezone
from flask import Blueprint, jsonify, request
from app.auth.decorators import get_current_user, role_required
from app.extensions import db, socketio
from app.models import Asset, Inspection, Issue, IssueHistory, Location, User
from app.services.alert_service import create_alert_and_notify
from app.services.upload_service import save_uploaded_image

issues_bp = Blueprint("issues", __name__, url_prefix="/api/issues")

VALID_SEVERITIES = {"Low", "Medium", "High", "Critical"}
VALID_STATUSES = {"Open", "Assigned", "In Progress", "Resolved", "Closed"}


def _next_issue_code() -> str:
    year = datetime.now(timezone.utc).year
    count = Issue.query.count() + 1
    while True:
        candidate = f"ISS-{year}-{count:04d}"
        if not Issue.query.filter_by(issue_code=candidate).first():
            return candidate
        count += 1


@issues_bp.get("")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_issues():
    status = request.args.get("status")
    severity = request.args.get("severity")
    location_id = request.args.get("location_id", type=int)
    overdue_only = request.args.get("overdue_only", "false").lower() == "true"
    search = (request.args.get("search") or "").strip()

    query = Issue.query
    if status:
        query = query.filter(Issue.status == status)
    if severity:
        query = query.filter(Issue.severity == severity)
    if location_id:
        query = query.filter(Issue.location_id == location_id)
    if search:
        query = query.filter(
            (Issue.title.ilike(f"%{search}%"))
            | (Issue.issue_code.ilike(f"%{search}%"))
            | (Issue.category.ilike(f"%{search}%"))
        )

    issues = query.order_by(Issue.created_at.desc()).all()
    if overdue_only:
        issues = [i for i in issues if i.is_overdue]

    return jsonify({"issues": [i.to_dict(include_history=True) for i in issues]}), 200


@issues_bp.get("/<int:issue_id>")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def get_issue(issue_id: int):
    issue = db.session.get(Issue, issue_id)
    if not issue:
        return jsonify({"error": "Issue not found"}), 404
    return jsonify({"issue": issue.to_dict(include_history=True)}), 200


@issues_bp.post("")
@role_required("ADMIN", "INSPECTOR")
def create_issue():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    location_id = data.get("location_id")

    if not title or not description or not location_id:
        return jsonify({"error": "title, description, and location_id are required"}), 400

    loc = db.session.get(Location, int(location_id))
    if not loc:
        return jsonify({"error": "Location not found"}), 404

    severity = (data.get("severity") or "Medium").strip()
    if severity not in VALID_SEVERITIES:
        return jsonify({"error": f"Severity must be one of {sorted(VALID_SEVERITIES)}"}), 400

    assigned_to = int(data["assigned_to"]) if data.get("assigned_to") else None
    if assigned_to and not db.session.get(User, assigned_to):
        return jsonify({"error": "Assigned user not found"}), 404

    asset_id = int(data["asset_id"]) if data.get("asset_id") else None
    if asset_id and not db.session.get(Asset, asset_id):
        return jsonify({"error": "Asset not found"}), 404

    inspection_id = int(data["inspection_id"]) if data.get("inspection_id") else None
    if inspection_id and not db.session.get(Inspection, inspection_id):
        return jsonify({"error": "Inspection not found"}), 404

    due_dt = None
    if data.get("due_date"):
        try:
            due_dt = date.fromisoformat(data["due_date"])
        except ValueError:
            return jsonify({"error": "due_date must be YYYY-MM-DD"}), 400

    initial_status = "Assigned" if assigned_to else "Open"
    current = get_current_user()
    issue = Issue(
        issue_code=_next_issue_code(),
        title=title,
        description=description,
        category=(data.get("category") or "Equipment Defect").strip(),
        severity=severity,
        status=initial_status,
        location_id=loc.id,
        asset_id=asset_id,
        inspection_id=inspection_id,
        reported_by=current.id,
        assigned_to=assigned_to,
        due_date=due_dt,
    )
    db.session.add(issue)
    db.session.flush()

    db.session.add(
        IssueHistory(
            issue_id=issue.id,
            changed_by=current.id,
            field_changed="status",
            old_value=None,
            new_value=initial_status,
            comment="Issue created.",
        )
    )
    db.session.commit()

    if severity == "Critical":
        create_alert_and_notify(
            title=f"Critical Issue Reported: {issue.issue_code}",
            description=f"{issue.title} at {loc.name}",
            severity="Critical",
            alert_type="ISSUE_CRITICAL",
            location_id=loc.id,
            asset_id=asset_id,
            issue_id=issue.id,
            commit=True,
        )

    try:
        socketio.emit("issue:updated", issue.to_dict(), namespace="/")
    except Exception:
        pass
    return jsonify({"issue": issue.to_dict(include_history=True)}), 201


@issues_bp.put("/<int:issue_id>")
@role_required("ADMIN", "INSPECTOR")
def update_issue(issue_id: int):
    issue = db.session.get(Issue, issue_id)
    if not issue:
        return jsonify({"error": "Issue not found"}), 404
    data = request.get_json(silent=True) or {}
    current = get_current_user()

    if "status" in data and data["status"] and data["status"] != issue.status:
        new_status = data["status"].strip()
        if new_status not in VALID_STATUSES:
            return jsonify({"error": f"Invalid status '{new_status}'"}), 400
        old_status = issue.status
        issue.status = new_status
        if new_status in {"Resolved", "Closed"} and not issue.resolved_at:
            issue.resolved_at = datetime.now(timezone.utc)
        elif new_status not in {"Resolved", "Closed"}:
            issue.resolved_at = None
        db.session.add(
            IssueHistory(
                issue_id=issue.id,
                changed_by=current.id,
                field_changed="status",
                old_value=old_status,
                new_value=new_status,
                comment=(data.get("comment") or "").strip() or None,
            )
        )

    if "assigned_to" in data:
        new_assignee = int(data["assigned_to"]) if data["assigned_to"] else None
        if new_assignee != issue.assigned_to:
            if new_assignee and not db.session.get(User, new_assignee):
                return jsonify({"error": "Assignee not found"}), 404
            old_name = issue.assignee.full_name if issue.assignee else "Unassigned"
            new_user = db.session.get(User, new_assignee) if new_assignee else None
            new_name = new_user.full_name if new_user else "Unassigned"
            issue.assigned_to = new_assignee
            db.session.add(
                IssueHistory(
                    issue_id=issue.id,
                    changed_by=current.id,
                    field_changed="assigned_to",
                    old_value=old_name,
                    new_value=new_name,
                    comment=(data.get("comment") or "").strip() or None,
                )
            )

    if "severity" in data and data["severity"] in VALID_SEVERITIES:
        if data["severity"] != issue.severity:
            old_sev = issue.severity
            issue.severity = data["severity"]
            db.session.add(
                IssueHistory(
                    issue_id=issue.id,
                    changed_by=current.id,
                    field_changed="severity",
                    old_value=old_sev,
                    new_value=issue.severity,
                    comment=(data.get("comment") or "").strip() or None,
                )
            )

    if "due_date" in data:
        issue.due_date = date.fromisoformat(data["due_date"]) if data["due_date"] else None
    if "title" in data and data["title"].strip():
        issue.title = data["title"].strip()
    if "description" in data and data["description"].strip():
        issue.description = data["description"].strip()
    if "category" in data and data["category"].strip():
        issue.category = data["category"].strip()

    db.session.commit()
    try:
        socketio.emit("issue:updated", issue.to_dict(), namespace="/")
    except Exception:
        pass
    return jsonify({"issue": issue.to_dict(include_history=True)}), 200


@issues_bp.post("/<int:issue_id>/upload")
@role_required("ADMIN", "INSPECTOR")
def upload_issue_photo(issue_id: int):
    issue = db.session.get(Issue, issue_id)
    if not issue:
        return jsonify({"error": "Issue not found"}), 404
    file = request.files.get("file")
    try:
        rel_path = save_uploaded_image(file, subfolder="issues")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    issue.attachment_path = rel_path
    db.session.commit()
    return jsonify({"issue": issue.to_dict(include_history=True), "attachment_path": rel_path}), 200
