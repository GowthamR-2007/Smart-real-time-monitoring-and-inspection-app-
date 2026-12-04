"""Main Dashboard statistics, charts, and real-time activity feed routes."""

from datetime import date, datetime, timedelta, timezone
from flask import Blueprint, jsonify
from app.auth.decorators import role_required
from app.models import Alert, Asset, Inspection, Issue, Location

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("/summary")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def get_dashboard_summary():
    total_locations = Location.query.count()
    active_monitoring_points = Asset.query.filter_by(is_active=True).count()
    total_inspections = Inspection.query.count()
    completed_inspections = Inspection.query.filter_by(status="Completed").count()
    pending_inspections = Inspection.query.filter(
        Inspection.status.in_(["Scheduled", "In Progress", "Overdue"])
    ).count()
    open_issues = Issue.query.filter(
        Issue.status.in_(["Open", "Assigned", "In Progress"])
    ).count()
    critical_alerts = Alert.query.filter_by(
        severity="Critical", is_acknowledged=False
    ).count()

    # Charts computed strictly from database records
    all_inspections = Inspection.query.all()
    insp_status_map = {}
    for insp in all_inspections:
        insp_status_map[insp.status] = insp_status_map.get(insp.status, 0) + 1
    inspection_completion_chart = [
        {"name": status, "value": count}
        for status, count in insp_status_map.items()
    ]

    all_issues = Issue.query.all()
    issue_status_map = {}
    for iss in all_issues:
        issue_status_map[iss.status] = issue_status_map.get(iss.status, 0) + 1
    issue_status_chart = [
        {"name": status, "value": count}
        for status, count in issue_status_map.items()
    ]

    # Weekly performance (last 6 weeks)
    today = date.today()
    weekly_chart = []
    for w in range(5, -1, -1):
        start_d = today - timedelta(days=today.weekday() + w * 7)
        end_d = start_d + timedelta(days=6)
        label = start_d.strftime("%b %d")
        in_week = [
            i for i in all_inspections if start_d <= i.scheduled_date <= end_d
        ]
        weekly_chart.append(
            {
                "period": label,
                "completed": sum(1 for i in in_week if i.status == "Completed"),
                "pending": sum(1 for i in in_week if i.status != "Completed"),
            }
        )

    # Monthly performance (last 6 months)
    monthly_chart = []
    for m in range(5, -1, -1):
        # approximate month bucket cleanly
        year = today.year
        month = today.month - m
        while month <= 0:
            month += 12
            year -= 1
        label = f"{year}-{month:02d}"
        in_month = [
            i
            for i in all_inspections
            if i.scheduled_date.year == year and i.scheduled_date.month == month
        ]
        monthly_chart.append(
            {
                "period": label,
                "completed": sum(1 for i in in_month if i.status == "Completed"),
                "pending": sum(1 for i in in_month if i.status != "Completed"),
            }
        )

    recent_inspections = (
        Inspection.query.order_by(Inspection.updated_at.desc()).limit(6).all()
    )
    critical_alert_list = (
        Alert.query.filter(Alert.severity.in_(["Critical", "High"]))
        .order_by(Alert.is_acknowledged.asc(), Alert.created_at.desc())
        .limit(6)
        .all()
    )

    # Initial real-time activity feed seeded from recent DB events
    activity_feed = []
    for alert in Alert.query.order_by(Alert.created_at.desc()).limit(6).all():
        activity_feed.append(
            {
                "id": f"alert-{alert.id}",
                "type": "alert",
                "severity": alert.severity,
                "title": alert.title,
                "message": alert.description,
                "is_simulated": alert.is_simulated_source,
                "timestamp": alert.created_at.isoformat() if alert.created_at else None,
            }
        )
    for insp in recent_inspections[:4]:
        activity_feed.append(
            {
                "id": f"insp-{insp.id}",
                "type": "inspection",
                "severity": "Normal" if insp.status == "Completed" else "Medium",
                "title": f"{insp.inspection_code}: {insp.status}",
                "message": f"{insp.title} ({insp.location.name if insp.location else ''})",
                "is_simulated": False,
                "timestamp": insp.updated_at.isoformat() if insp.updated_at else None,
            }
        )
    activity_feed.sort(key=lambda x: x["timestamp"] or "", reverse=True)

    return (
        jsonify(
            {
                "stats": {
                    "total_locations": total_locations,
                    "active_monitoring_points": active_monitoring_points,
                    "total_inspections": total_inspections,
                    "completed_inspections": completed_inspections,
                    "pending_inspections": pending_inspections,
                    "open_issues": open_issues,
                    "critical_alerts": critical_alerts,
                },
                "charts": {
                    "inspection_completion": inspection_completion_chart,
                    "issue_status": issue_status_chart,
                    "weekly_performance": weekly_chart,
                    "monthly_performance": monthly_chart,
                },
                "recent_inspections": [i.to_dict() for i in recent_inspections],
                "critical_alerts": [a.to_dict() for a in critical_alert_list],
                "activity_feed": activity_feed[:10],
                "generated_at": datetime.now(timezone.utc).isoformat(),
            }
        ),
        200,
    )
