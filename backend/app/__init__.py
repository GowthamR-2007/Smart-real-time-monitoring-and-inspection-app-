"""Flask application factory for Smart Real-Time Monitoring & Inspection App."""

import os
from pathlib import Path
from flask import Flask, jsonify
from sqlalchemy import text
from app.config import config_by_name
from app.extensions import cors, db, jwt, migrate, socketio
from app.models import TokenBlocklist
from app.routes import register_blueprints
from app.services.alert_service import check_overdue_inspections_and_critical_issues
from app.services.seed_service import seed_database
from app.services.sensor_simulator import sensor_simulator
import app.sockets.events  # noqa: F401


def create_app(config_name: str | None = None) -> Flask:
    env_name = config_name or os.getenv("FLASK_ENV", "development")
    cfg = config_by_name.get(env_name, config_by_name["development"])

    app = Flask(__name__)
    app.config.from_object(cfg)

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError(
            "DATABASE_URL is not configured. Copy .env.example to .env and set DATABASE_URL."
        )

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )
    socketio.init_app(
        app,
        cors_allowed_origins=(
            "*" if "*" in app.config["CORS_ORIGINS"] else app.config["CORS_ORIGINS"]
        ),
    )

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(_jwt_header, jwt_payload):
        jti = jwt_payload.get("jti")
        return TokenBlocklist.query.filter_by(jti=jti).first() is not None

    @jwt.revoked_token_loader
    def revoked_token_callback(_jwt_header, _jwt_payload):
        return jsonify({"error": "Token has been revoked. Please log in again."}), 401

    @jwt.expired_token_loader
    def expired_token_callback(_jwt_header, _jwt_payload):
        return jsonify({"error": "Session expired. Please log in again."}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(reason):
        return jsonify({"error": f"Authorization required: {reason}"}), 401

    register_blueprints(app)

    @app.get("/api/health")
    def health_check():
        try:
            db.session.execute(text("SELECT 1"))
            db_status = "connected"
        except Exception:
            return (
                jsonify(
                    {
                        "status": "degraded",
                        "service": "smart-monitoring-backend",
                        "database": "disconnected",
                    }
                ),
                503,
            )
        return (
            jsonify(
                {
                    "status": "healthy",
                    "service": "smart-monitoring-backend",
                    "database": db_status,
                }
            ),
            200,
        )

    @app.errorhandler(413)
    def file_too_large(_err):
        return jsonify({"error": "Uploaded file exceeds maximum allowed size"}), 413

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(500)
    def server_error(_err):
        return jsonify({"error": "Internal server error"}), 500

    @app.cli.command("seed")
    def seed_cmd():
        """Seed roles and demonstration data into PostgreSQL."""
        seed_database()
        print("Database seeded successfully.")

    @app.cli.command("check-alerts")
    def check_alerts_cmd():
        """Evaluate overdue inspections and critical issues."""
        count = check_overdue_inspections_and_critical_issues()
        print(f"Alert check complete. Created {count} new alert(s).")

    return app


def start_background_services(app: Flask):
    """Start DEMO/SIMULATED sensor service when enabled and outside reloader parent."""
    if app.config.get("TESTING"):
        return
    if app.config.get("ENABLE_SENSOR_SIMULATOR"):
        # Avoid duplicate thread in Flask debug reloader parent process
        if not app.debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
            sensor_simulator.start(app)
