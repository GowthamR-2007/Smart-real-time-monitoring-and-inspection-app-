"""Reporting query aggregations, CSV export, and ReportLab PDF export."""

import csv
import io
from datetime import date, datetime, timedelta, timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func
from app.extensions import db
from app.models import (
    Asset,
    Inspection,
    InspectionResult,
    Issue,
    Location,
    MonitoringReading,
    User,
)


def _parse_filters(args: dict):
    date_from = None
    date_to = None
    if args.get("date_from"):
        date_from = date.fromisoformat(args["date_from"])
    if args.get("date_to"):
        date_to = date.fromisoformat(args["date_to"])
    location_id = int(args["location_id"]) if args.get("location_id") else None
    status = args.get("status") or None
    return date_from, date_to, location_id, status


def build_report_data(report_type: str, args: dict) -> dict:
    """Build structured report payload (summary, chart_data, columns, rows) from PostgreSQL."""
    date_from, date_to, location_id, status = _parse_filters(args)
    today = date.today()

    if report_type in {"daily", "weekly", "monthly", "failed"}:
        query = Inspection.query
        if report_type == "daily" and not date_from:
            date_from = today - timedelta(days=7)
        elif report_type == "weekly" and not date_from:
            date_from = today - timedelta(days=28)
        elif report_type == "monthly" and not date_from:
            date_from = today - timedelta(days=180)

        if date_from:
            query = query.filter(Inspection.scheduled_date >= date_from)
        if date_to:
            query = query.filter(Inspection.scheduled_date <= date_to)
        if location_id:
            query = query.filter(Inspection.location_id == location_id)
        if status:
            query = query.filter(Inspection.status == status)

        inspections = query.order_by(Inspection.scheduled_date.desc()).all()

        if report_type == "failed":
            failed_rows = []
            for insp in inspections:
                fail_items = [r for r in insp.results if r.result == "Fail"]
                for r in fail_items:
                    failed_rows.append(
                        {
                            "inspection_code": insp.inspection_code,
                            "title": insp.title,
                            "location": insp.location.name if insp.location else "-",
                            "inspector": insp.inspector.full_name
                            if insp.inspector
                            else "-",
                            "date": insp.scheduled_date.isoformat(),
                            "failed_item": r.checklist_item.title
                            if r.checklist_item
                            else "-",
                            "remarks": r.remarks or "-",
                        }
                    )
            by_loc = {}
            for row in failed_rows:
                by_loc[row["location"]] = by_loc.get(row["location"], 0) + 1
            return {
                "report_type": "failed",
                "title": "Failed Inspection Checklist Report",
                "columns": [
                    "inspection_code",
                    "title",
                    "location",
                    "inspector",
                    "date",
                    "failed_item",
                    "remarks",
                ],
                "rows": failed_rows,
                "chart_data": [
                    {"name": k, "count": v} for k, v in by_loc.items()
                ],
                "summary": {
                    "total_failed_items": len(failed_rows),
                    "affected_inspections": len(
                        {r["inspection_code"] for r in failed_rows}
                    ),
                },
            }

        rows = []
        bucket_counts: dict[str, dict] = {}
        for insp in inspections:
            s = insp.to_dict()["summary"]
            rows.append(
                {
                    "inspection_code": insp.inspection_code,
                    "title": insp.title,
                    "location": insp.location.name if insp.location else "-",
                    "inspector": insp.inspector.full_name if insp.inspector else "-",
                    "scheduled_date": insp.scheduled_date.isoformat(),
                    "priority": insp.priority,
                    "status": insp.status,
                    "pass_count": s["pass"],
                    "fail_count": s["fail"],
                }
            )
            if report_type == "monthly":
                key = insp.scheduled_date.strftime("%Y-%m")
            elif report_type == "weekly":
                iso = insp.scheduled_date.isocalendar()
                key = f"{iso.year}-W{iso.week:02d}"
            else:
                key = insp.scheduled_date.isoformat()
            bucket = bucket_counts.setdefault(
                key, {"period": key, "completed": 0, "pending": 0, "total": 0}
            )
            bucket["total"] += 1
            if insp.status == "Completed":
                bucket["completed"] += 1
            else:
                bucket["pending"] += 1

        chart_data = sorted(bucket_counts.values(), key=lambda x: x["period"])
        return {
            "report_type": report_type,
            "title": f"{report_type.capitalize()} Inspection Report",
            "columns": [
                "inspection_code",
                "title",
                "location",
                "inspector",
                "scheduled_date",
                "priority",
                "status",
                "pass_count",
                "fail_count",
            ],
            "rows": rows,
            "chart_data": chart_data,
            "summary": {
                "total": len(rows),
                "completed": sum(1 for r in rows if r["status"] == "Completed"),
                "overdue": sum(1 for r in rows if r["status"] == "Overdue"),
            },
        }

    if report_type == "issues":
        query = Issue.query
        if date_from:
            query = query.filter(
                Issue.created_at >= datetime.combine(date_from, datetime.min.time(), tzinfo=timezone.utc)
            )
        if date_to:
            query = query.filter(
                Issue.created_at <= datetime.combine(date_to, datetime.max.time(), tzinfo=timezone.utc)
            )
        if location_id:
            query = query.filter(Issue.location_id == location_id)
        if status:
            query = query.filter(Issue.status == status)

        issues = query.order_by(Issue.created_at.desc()).all()
        rows = [
            {
                "issue_code": i.issue_code,
                "title": i.title,
                "category": i.category,
                "severity": i.severity,
                "status": i.status,
                "location": i.location.name if i.location else "-",
                "assignee": i.assignee.full_name if i.assignee else "Unassigned",
                "due_date": i.due_date.isoformat() if i.due_date else "-",
                "overdue": "Yes" if i.is_overdue else "No",
            }
            for i in issues
        ]
        by_sev = {}
        for i in issues:
            by_sev[i.severity] = by_sev.get(i.severity, 0) + 1
        return {
            "report_type": "issues",
            "title": "Issue & Defect Summary Report",
            "columns": [
                "issue_code",
                "title",
                "category",
                "severity",
                "status",
                "location",
                "assignee",
                "due_date",
                "overdue",
            ],
            "rows": rows,
            "chart_data": [{"name": k, "count": v} for k, v in by_sev.items()],
            "summary": {
                "total": len(issues),
                "open": sum(
                    1 for i in issues if i.status not in {"Resolved", "Closed"}
                ),
                "critical": sum(1 for i in issues if i.severity == "Critical"),
            },
        }

    if report_type == "monitoring":
        query = MonitoringReading.query.join(Asset)
        if date_from:
            query = query.filter(
                MonitoringReading.recorded_at
                >= datetime.combine(date_from, datetime.min.time(), tzinfo=timezone.utc)
            )
        if date_to:
            query = query.filter(
                MonitoringReading.recorded_at
                <= datetime.combine(date_to, datetime.max.time(), tzinfo=timezone.utc)
            )
        if location_id:
            query = query.filter(Asset.location_id == location_id)
        if status:
            query = query.filter(MonitoringReading.operational_status == status)

        readings = (
            query.order_by(MonitoringReading.recorded_at.desc()).limit(250).all()
        )
        rows = [
            {
                "recorded_at": r.recorded_at.strftime("%Y-%m-%d %H:%M:%S"),
                "location": r.asset.location.name
                if r.asset and r.asset.location
                else "-",
                "asset": r.asset.name if r.asset else "-",
                "temperature_c": round(r.temperature, 2),
                "humidity_pct": round(r.humidity, 2),
                "pressure_kpa": round(r.pressure, 2)
                if r.pressure is not None
                else "-",
                "status": r.operational_status,
                "source": "DEMO/SIMULATED" if r.is_simulated else r.source_type,
            }
            for r in readings
        ]
        chart_data = [
            {
                "time": r.recorded_at.strftime("%H:%M:%S"),
                "temperature": round(r.temperature, 2),
                "humidity": round(r.humidity, 2),
            }
            for r in reversed(readings[:30])
        ]
        return {
            "report_type": "monitoring",
            "title": "Monitoring Telemetry History Report",
            "columns": [
                "recorded_at",
                "location",
                "asset",
                "temperature_c",
                "humidity_pct",
                "pressure_kpa",
                "status",
                "source",
            ],
            "rows": rows,
            "chart_data": chart_data,
            "summary": {
                "total_readings": len(rows),
                "abnormal": sum(1 for r in rows if r["status"] != "Normal"),
            },
        }

    # Inspector performance report
    inspectors = User.query.join(User.role).filter_by(name="INSPECTOR").all()
    if not inspectors:
        inspectors = User.query.all()
    rows = []
    chart_data = []
    for user in inspectors:
        q = Inspection.query.filter(Inspection.inspector_id == user.id)
        if date_from:
            q = q.filter(Inspection.scheduled_date >= date_from)
        if date_to:
            q = q.filter(Inspection.scheduled_date <= date_to)
        if location_id:
            q = q.filter(Inspection.location_id == location_id)
        assigned = q.all()
        completed = [i for i in assigned if i.status == "Completed"]
        overdue = [i for i in assigned if i.status == "Overdue"]
        rate = round((len(completed) / len(assigned)) * 100, 1) if assigned else 0.0
        rows.append(
            {
                "inspector": user.full_name,
                "department": user.department or "-",
                "assigned": len(assigned),
                "completed": len(completed),
                "overdue": len(overdue),
                "completion_rate_pct": rate,
            }
        )
        chart_data.append(
            {
                "name": user.full_name,
                "assigned": len(assigned),
                "completed": len(completed),
            }
        )
    return {
        "report_type": "inspector_performance",
        "title": "Inspector Performance Report",
        "columns": [
            "inspector",
            "department",
            "assigned",
            "completed",
            "overdue",
            "completion_rate_pct",
        ],
        "rows": rows,
        "chart_data": chart_data,
        "summary": {"inspectors_evaluated": len(rows)},
    }


def export_report_csv(report: dict) -> bytes:
    output = io.StringIO()
    columns = report["columns"]
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    for row in report["rows"]:
        writer.writerow({c: row.get(c, "") for c in columns})
    return output.getvalue().encode("utf-8")


def export_report_pdf(report: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), topMargin=30, bottomMargin=30)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"Smart Real-Time Monitoring & Inspection App — {report['title']}", styles["Title"]),
        Paragraph(
            f"Generated at: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | Total records: {len(report['rows'])}",
            styles["Normal"],
        ),
        Spacer(1, 14),
    ]

    columns = report["columns"]
    header = [c.replace("_", " ").title() for c in columns]
    table_data = [header]
    for row in report["rows"][:200]:
        table_data.append([str(row.get(c, ""))[:45] for c in columns])

    if len(table_data) == 1:
        table_data.append(["No matching records found"] + [""] * (len(columns) - 1))

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    buffer.seek(0)
    return buffer.read()
