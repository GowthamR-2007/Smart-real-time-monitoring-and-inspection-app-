"""Flask-SocketIO real-time event handlers."""

from flask_jwt_extended import decode_token
from flask_socketio import emit, join_room
from app.extensions import socketio


@socketio.on("connect")
def handle_connect(auth=None):
    """Authenticate socket connection if token is provided and confirm readiness."""
    token = None
    if isinstance(auth, dict):
        token = auth.get("token")
    if token:
        try:
            decoded = decode_token(token)
            user_id = decoded.get("sub")
            if user_id:
                join_room(f"user_{user_id}")
        except Exception:
            pass
    emit("connected", {"status": "ok", "message": "Real-time stream connected"})


@socketio.on("disconnect")
def handle_disconnect():
    pass
