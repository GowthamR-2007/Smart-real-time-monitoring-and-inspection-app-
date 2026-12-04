"""Reports and Analytics REST API routes (JSON, CSV, PDF)."""

from flask import Blueprint, Response, jsonify, request
from app.auth.decorators import role_required
from app.services.report_service import (
    build_report_data,
    export_report_csv,
    export_report_pdf,
)

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")

VALID_REPORT_TYPES = {
    "daily",
    "weekly",
    "monthly",
    "failed",
    "issues",
    "monitoring",
    "inspector_performance",
}


@reports_bp.get("/<string:report_type>")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def get_report(report_type: str):
    if report_type not in VALID_REPORT_TYPES:
        return (
            jsonify(
                {
                    "error": f"Unknown report type '{report_type}'",
                    "valid_types": sorted(VALID_REPORT_TYPES),
                }
            ),
            400,
        )
    try:
        payload = build_report_data(report_type, request.args)
    except ValueError as exc:
        return jsonify({"error": f"Invalid filter parameter: {exc}"}), 400
    return jsonify(payload), 200


@reports_bp.get("/<string:report_type>/export")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def export_report(report_type: str):
    if report_type not in VALID_REPORT_TYPES:
        return jsonify({"error": f"Unknown report type '{report_type}'"}), 400
    fmt = (request.args.get("format") or "csv").lower()
    if fmt not in {"csv", "pdf"}:
        return jsonify({"error": "format must be 'csv' or 'pdf'"}), 400

    try:
        report = build_report_data(report_type, request.args)
    except ValueError as exc:
        return jsonify({"error": f"Invalid filter parameter: {exc}"}), 400

    if fmt == "csv":
        content = export_report_csv(report)
        return Response(
            content,
            mimetype="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename={report_type}_report.csv"
            },
        )

    content = export_report_pdf(report)
    return Response(
        content,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={report_type}_report.pdf"
        },
    )
