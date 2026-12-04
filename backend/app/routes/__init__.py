"""Blueprint registration."""

from app.routes.alerts import alerts_bp
from app.routes.auth import auth_bp
from app.routes.dashboard import dashboard_bp
from app.routes.docs import docs_bp
from app.routes.inspections import inspections_bp
from app.routes.issues import issues_bp
from app.routes.locations import locations_bp
from app.routes.monitoring import monitoring_bp
from app.routes.reports import reports_bp
from app.routes.settings import settings_bp
from app.routes.users import users_bp


def register_blueprints(app):
    for bp in (
        auth_bp,
        users_bp,
        locations_bp,
        monitoring_bp,
        inspections_bp,
        issues_bp,
        alerts_bp,
        reports_bp,
        dashboard_bp,
        settings_bp,
        docs_bp,
    ):
        app.register_blueprint(bp)
