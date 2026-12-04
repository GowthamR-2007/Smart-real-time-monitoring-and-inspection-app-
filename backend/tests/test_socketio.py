"""Tests for Flask-SocketIO real-time event emission."""

from app.extensions import socketio


def test_socketio_connect_and_realtime_reading_event(app, client, admin_headers):
    # Obtain valid token for socket handshake
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "admin@smartmonitor.io", "password": "Admin@123"},
    )
    token = login_resp.get_json()["access_token"]

    socket_client = socketio.test_client(
        app, flask_test_client=client, auth={"token": token}
    )
    assert socket_client.is_connected()

    received = socket_client.get_received()
    assert any(pkt["name"] == "connected" for pkt in received)

    # Trigger an ingestion event and verify Socket.IO broadcasts monitoring:reading & alert:created
    resp = client.post(
        "/api/monitoring/ingest",
        headers=admin_headers,
        json={
            "asset_id": 1,
            "temperature": 46.0,
            "humidity": 87.0,
            "pressure": 119.5,
            "source_type": "API",
            "is_simulated": False,
        },
    )
    assert resp.status_code == 201

    events = socket_client.get_received()
    event_names = {pkt["name"] for pkt in events}
    assert "monitoring:reading" in event_names
    assert "alert:created" in event_names
    socket_client.disconnect()
