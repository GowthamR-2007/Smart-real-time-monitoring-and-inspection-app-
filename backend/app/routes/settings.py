"""System settings and secure uploaded file serving routes."""

from pathlib import Path
from flask import Blueprint, Response, current_app, jsonify, request, send_from_directory
from app.auth.decorators import role_required
from app.extensions import db
from app.models import StoredFile, SystemSetting

settings_bp = Blueprint("settings", __name__, url_prefix="/api")


@settings_bp.get("/settings")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_settings():
    settings = SystemSetting.query.order_by(SystemSetting.key.asc()).all()
    return jsonify({"settings": [s.to_dict() for s in settings]}), 200


@settings_bp.put("/settings")
@role_required("ADMIN")
def update_settings():
    data = request.get_json(silent=True) or {}
    updates = data.get("settings")
    if not isinstance(updates, dict):
        return jsonify({"error": "settings object is required"}), 400

    for key, val in updates.items():
        if key == "simulator_interval_seconds":
            try:
                if int(val) < 2:
                    return jsonify({"error": "simulator_interval_seconds must be >= 2"}), 400
            except (TypeError, ValueError):
                return jsonify({"error": "simulator_interval_seconds must be an integer"}), 400

        setting = SystemSetting.query.filter_by(key=key).first()
        if not setting:
            setting = SystemSetting(key=key, value=str(val))
            db.session.add(setting)
        else:
            setting.value = str(val)

    db.session.commit()
    settings = SystemSetting.query.order_by(SystemSetting.key.asc()).all()
    return jsonify({"settings": [s.to_dict() for s in settings]}), 200


@settings_bp.get("/uploads/<path:filename>")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def serve_upload(filename: str):
    """Serve uploaded inspection/issue images safely from DB or UPLOAD_FOLDER."""
    clean_rel = filename.replace("\\", "/").lstrip("/")
    if ".." in clean_rel.split("/"):
        return jsonify({"error": "Invalid file path"}), 400

    stored = StoredFile.query.filter_by(relative_path=clean_rel).first()
    if stored:
        return Response(stored.data, mimetype=stored.content_type)

    upload_root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    requested = (upload_root / clean_rel).resolve()
    if not str(requested).startswith(str(upload_root)) or not requested.is_file():
        return jsonify({"error": "File not found"}), 404
    rel = requested.relative_to(upload_root)
    return send_from_directory(str(upload_root), str(rel).replace("\\", "/"))
