"""OpenAPI 3.0 specification and interactive Swagger UI API documentation routes."""

from flask import Blueprint, Response, jsonify

docs_bp = Blueprint("docs", __name__, url_prefix="/api/docs")

OPENAPI_SPEC = {
    "openapi": "3.0.3",
    "info": {
        "title": "Smart Real-Time Monitoring & Inspection App API",
        "version": "1.0.0",
        "description": "REST API for facility monitoring, digital inspections, defect/issue tracking, real-time alerts, and PDF/CSV reporting.",
    },
    "components": {
        "securitySchemes": {
            "bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
        }
    },
    "security": [{"bearerAuth": []}],
    "paths": {
        "/api/health": {"get": {"summary": "Health check", "responses": {"200": {"description": "Healthy"}}}},
        "/api/auth/login": {"post": {"summary": "Authenticate and obtain JWT access token", "responses": {"200": {"description": "Authenticated"}}}},
        "/api/auth/register": {"post": {"summary": "Register new VIEWER account", "responses": {"201": {"description": "Created"}}}},
        "/api/auth/logout": {"post": {"summary": "Revoke current JWT token", "responses": {"200": {"description": "Logged out"}}}},
        "/api/auth/forgot-password": {"post": {"summary": "Request password reset token", "responses": {"200": {"description": "Token generated"}}}},
        "/api/auth/reset-password": {"post": {"summary": "Reset password using token", "responses": {"200": {"description": "Password reset"}}}},
        "/api/auth/me": {"get": {"summary": "Get current user profile"}, "put": {"summary": "Update current user profile"}},
        "/api/users": {"get": {"summary": "List users"}, "post": {"summary": "Create user (ADMIN)"}},
        "/api/users/{id}": {"put": {"summary": "Update user/role (ADMIN)"}, "delete": {"summary": "Deactivate user (ADMIN)"}},
        "/api/locations": {"get": {"summary": "List monitoring locations"}, "post": {"summary": "Create location (ADMIN)"}},
        "/api/locations/{id}": {"get": {"summary": "Get location details"}, "put": {"summary": "Update location (ADMIN)"}, "delete": {"summary": "Delete location (ADMIN)"}},
        "/api/assets": {"get": {"summary": "List equipment/assets"}, "post": {"summary": "Create asset (ADMIN)"}},
        "/api/monitoring/live": {"get": {"summary": "Get latest telemetry for all active assets"}},
        "/api/monitoring/history": {"get": {"summary": "Get historical sensor readings"}},
        "/api/monitoring/ingest": {"post": {"summary": "Ingest real IoT sensor reading via API Key or JWT"}},
        "/api/monitoring/simulate-cycle": {"post": {"summary": "Trigger DEMO/SIMULATED sensor cycle"}},
        "/api/thresholds": {"get": {"summary": "List monitoring thresholds"}, "post": {"summary": "Create/update threshold (ADMIN)"}},
        "/api/templates": {"get": {"summary": "List inspection checklist templates"}, "post": {"summary": "Create template (ADMIN)"}},
        "/api/inspections": {"get": {"summary": "List inspections with filters"}, "post": {"summary": "Schedule & assign inspection (ADMIN)"}},
        "/api/inspections/{id}": {"get": {"summary": "Get inspection details & checklist"}},
        "/api/inspections/{id}/start": {"post": {"summary": "Start inspection (ADMIN/INSPECTOR)"}},
        "/api/inspections/{id}/save": {"put": {"summary": "Save inspection progress"}},
        "/api/inspections/{id}/complete": {"post": {"summary": "Complete inspection (FAIL requires remarks)"}},
        "/api/inspections/{id}/results/{result_id}/upload": {"post": {"summary": "Upload checklist item photographic evidence"}},
        "/api/issues": {"get": {"summary": "List issues & history"}, "post": {"summary": "Report new issue (ADMIN/INSPECTOR)"}},
        "/api/issues/{id}": {"get": {"summary": "Get issue details & audit history"}, "put": {"summary": "Update issue status/assignee/severity"}},
        "/api/issues/{id}/upload": {"post": {"summary": "Attach issue photograph"}},
        "/api/alerts": {"get": {"summary": "List system alerts"}},
        "/api/alerts/{id}/acknowledge": {"post": {"summary": "Acknowledge alert (ADMIN/INSPECTOR)"}},
        "/api/notifications": {"get": {"summary": "List current user notifications"}},
        "/api/notifications/{id}/read": {"post": {"summary": "Mark notification as read"}},
        "/api/reports/{report_type}": {"get": {"summary": "Fetch analytics report (daily, weekly, monthly, failed, issues, monitoring, inspector_performance)"}},
        "/api/reports/{report_type}/export": {"get": {"summary": "Export report as CSV or PDF"}},
        "/api/dashboard/summary": {"get": {"summary": "Fetch live KPIs, charts, and activity feed"}},
    },
}


@docs_bp.get("/openapi.json")
def openapi_json():
    return jsonify(OPENAPI_SPEC), 200


@docs_bp.get("")
def swagger_ui():
    html = """<!doctype html>
<html>
<head>
  <title>Smart Monitor API Docs</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css" />
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    SwaggerUIBundle({ url: '/api/docs/openapi.json', dom_id: '#swagger-ui' });
  </script>
</body>
</html>"""
    return Response(html, mimetype="text/html")
