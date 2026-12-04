"""Vercel Python Serverless Function entrypoint for the Flask backend API."""

import os
import sys
from pathlib import Path
from flask import Flask, jsonify
from sqlalchemy import inspect

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("FLASK_ENV", "production")
os.environ.setdefault("VERCEL", "1")

_initialized = False


def _build_serverless_app():
    if not os.getenv("DATABASE_URL"):
        fallback = Flask(__name__)

        @fallback.route("/api/<path:_any>", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
        @fallback.route("/api", methods=["GET"])
        def missing_db(_any=None):
            return (
                jsonify(
                    {
                        "error": "DATABASE_URL is not configured in Vercel Environment Variables.",
                        "hint": "Add a cloud PostgreSQL DATABASE_URL (Neon/Supabase/Vercel Postgres) in Vercel Project Settings.",
                    }
                ),
                503,
            )

        return fallback

    from app import create_app
    from app.extensions import db
    from app.models import Role
    from app.services.seed_service import seed_database

    flask_app = create_app("production")

    @flask_app.before_request
    def _ensure_db_ready():
        global _initialized
        if _initialized:
            return
        inspector = inspect(db.engine)
        if not inspector.has_table("roles") or not inspector.has_table("stored_files"):
            db.create_all()
        if Role.query.count() == 0:
            seed_database()
        _initialized = True

    return flask_app


app = _build_serverless_app()
