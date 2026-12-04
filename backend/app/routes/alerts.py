"""Alert and Notification REST API routes."""

from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from app.auth.decorators import get_current_user, role_required
from app.extensions import db, socketio
from app.models import Alert, Notification

alerts_bp = Blueprint("alerts", __name__, url_prefix="/api")


@alerts_bp.get("/alerts")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_alerts():
    severity = request.args.get("severity")
    acknowledged = request.args.get("acknowledged")
    alert_type = request.args.get("alert_type")

    query = Alert.query
    if severity:
        query = query.filter(Alert.severity == severity)
    if acknowledged in {"true", "false"}:
        query = query.filter(Alert.is_acknowledged == (acknowledged == "true"))
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)

    alerts = query.order_by(Alert.created_at.desc()).limit(150).all()
    return jsonify({"alerts": [a.to_dict() for a in alerts]}), 200


@alerts_bp.post("/alerts/<int:alert_id>/acknowledge")
@role_required("ADMIN", "INSPECTOR")
def acknowledge_alert(alert_id: int):
    alert = db.session.get(Alert, alert_id)
    if not alert:
        return jsonify({"error": "Alert not found"}), 404
    user = get_current_user()
    if not alert.is_acknowledged:
        alert.is_acknowledged = True
        alert.acknowledged_by = user.id
        alert.acknowledged_at = datetime.now(timezone.utc)
        db.session.commit()
        try:
            socketio.emit("alert:acknowledged", alert.to_dict(), namespace="/")
        except Exception:
            pass
    return jsonify({"alert": alert.to_dict()}), 200


@alerts_bp.get("/notifications")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_notifications():
    user = get_current_user()
    unread_only = request.args.get("unread_only", "false").lower() == "true"
    query = Notification.query.filter_by(user_id=user.id)
    if unread_only:
        query = query.filter_by(is_read=False)
    items = query.order_by(Notification.created_at.desc()).limit(100).all()
    unread_count = Notification.query.filter_by(user_id=user.id, is_read=False).count()
    return (
        jsonify(
            {
                "notifications": [n.to_dict() for n in items],
                "unread_count": unread_count,
            }
        ),
        200,
    )


@alerts_bp.post("/notifications/<int:notification_id>/read")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def mark_notification_read(notification_id: int):
    user = get_current_user()
    notif = Notification.query.filter_by(id=notification_id, user_id=user.id).first()
    if not notif:
        return jsonify({"error": "Notification not found"}), 404
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"notification": notif.to_dict()}), 200


@alerts_bp.post("/notifications/read-all")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def mark_all_notifications_read():
    user = get_current_user()
    now = datetime.now(timezone.utc)
    Notification.query.filter_by(user_id=user.id, is_read=False).update(
        {"is_read": True, "read_at": now}
    )
    db.session.commit()
    return jsonify({"message": "All notifications marked as read"}), 200
