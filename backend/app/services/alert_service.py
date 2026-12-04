"""Alert generation, notification fan-out, and Socket.IO broadcast service."""

from datetime import date, datetime, timezone
from app.extensions import db, socketio
from app.models import Alert, Inspection, Issue, Notification, User


def create_alert_and_notify(
    *,
    title: str,
    description: str,
    severity: str,
    alert_type: str,
    location_id: int | None = None,
    asset_id: int | None = None,
    inspection_id: int | None = None,
    issue_id: int | None = None,
    is_simulated_source: bool = False,
    commit: bool = True,
) -> Alert:
    """Persist an Alert, create Notifications for active users, and emit Socket.IO event."""
    alert = Alert(
        title=title,
        description=description,
        severity=severity,
        alert_type=alert_type,
        location_id=location_id,
        asset_id=asset_id,
        inspection_id=inspection_id,
        issue_id=issue_id,
        is_simulated_source=is_simulated_source,
    )
    db.session.add(alert)
    db.session.flush()

    active_users = User.query.filter_by(is_active=True).all()
    for user in active_users:
        notif = Notification(
            user_id=user.id,
            alert_id=alert.id,
            title=title,
            message=description,
            severity=severity,
            is_read=False,
        )
        db.session.add(notif)

    if commit:
        db.session.commit()

    payload = alert.to_dict()
    try:
        socketio.emit("alert:created", payload, namespace="/")
        socketio.emit(
            "dashboard:activity",
            {
                "id": f"alert-{alert.id}",
                "type": "alert",
                "severity": alert.severity,
                "title": alert.title,
                "message": alert.description,
                "is_simulated": alert.is_simulated_source,
                "timestamp": alert.created_at.isoformat()
                if alert.created_at
                else datetime.now(timezone.utc).isoformat(),
            },
            namespace="/",
        )
    except Exception:
        # Socket broadcast failure must never roll back persisted database alert
        pass

    return alert


def check_overdue_inspections_and_critical_issues() -> int:
    """Scan for overdue inspections and unresolved critical issues, generating alerts once."""
    today = date.today()
    created_count = 0

    overdue_inspections = Inspection.query.filter(
        Inspection.status.in_(["Scheduled", "In Progress"]),
        Inspection.scheduled_date < today,
    ).all()

    for insp in overdue_inspections:
        insp.status = "Overdue"
        existing = Alert.query.filter_by(
            inspection_id=insp.id,
            alert_type="INSPECTION_OVERDUE",
            is_acknowledged=False,
        ).first()
        if not existing:
            create_alert_and_notify(
                title=f"Overdue Inspection: {insp.inspection_code}",
                description=f"Inspection '{insp.title}' scheduled for {insp.scheduled_date.isoformat()} is overdue.",
                severity="High",
                alert_type="INSPECTION_OVERDUE",
                location_id=insp.location_id,
                asset_id=insp.asset_id,
                inspection_id=insp.id,
                commit=False,
            )
            created_count += 1

    critical_issues = Issue.query.filter(
        Issue.severity == "Critical",
        Issue.status.in_(["Open", "Assigned", "In Progress"]),
    ).all()
    for issue in critical_issues:
        if issue.is_overdue:
            existing = Alert.query.filter_by(
                issue_id=issue.id,
                alert_type="ISSUE_CRITICAL",
                is_acknowledged=False,
            ).first()
            if not existing:
                create_alert_and_notify(
                    title=f"Unresolved Critical Issue: {issue.issue_code}",
                    description=f"Critical issue '{issue.title}' is unresolved and past due ({issue.due_date}).",
                    severity="Critical",
                    alert_type="ISSUE_CRITICAL",
                    location_id=issue.location_id,
                    asset_id=issue.asset_id,
                    issue_id=issue.id,
                    commit=False,
                )
                created_count += 1

    if created_count > 0 or overdue_inspections:
        db.session.commit()
    return created_count
