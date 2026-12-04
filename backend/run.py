"""Local development entrypoint running Flask + Flask-SocketIO."""

import os
from app import create_app, start_background_services
from app.extensions import socketio

app = create_app()

if __name__ == "__main__":
    start_background_services(app)
    host = os.getenv("BACKEND_HOST", "0.0.0.0")
    port = int(os.getenv("PORT") or os.getenv("BACKEND_PORT", "5000"))
    socketio.run(
        app,
        host=host,
        port=port,
        debug=False,
        use_reloader=False,
        allow_unsafe_werkzeug=True,
    )
