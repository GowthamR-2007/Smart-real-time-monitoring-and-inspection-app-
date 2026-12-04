"""Tests for monitoring ingestion, threshold alerts, dashboard stats, and PDF/CSV reports."""


def test_health_endpoint_reports_connected_db(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"


def test_threshold_breach_generates_alert_and_updates_dashboard(client, admin_headers):
    before_dash = client.get("/api/dashboard/summary", headers=admin_headers).get_json()
    before_alerts = before_dash["stats"]["critical_alerts"]

    # Ingest a reading exceeding critical temperature threshold (40C+)
    ingest_resp = client.post(
        "/api/monitoring/ingest",
        headers=admin_headers,
        json={
            "asset_id": 1,
            "temperature": 48.5,
            "humidity": 88.0,
            "pressure": 122.0,
            "source_type": "API",
            "is_simulated": False,
        },
    )
    assert ingest_resp.status_code == 201
    payload = ingest_resp.get_json()
    assert payload["reading"]["operational_status"] == "Critical"
    assert payload["alert_triggered"] is not None
    alert_id = payload["alert_triggered"]["id"]

    after_dash = client.get("/api/dashboard/summary", headers=admin_headers).get_json()
    assert after_dash["stats"]["critical_alerts"] >= before_alerts + 1

    # Acknowledge the alert
    ack_resp = client.post(
        f"/api/alerts/{alert_id}/acknowledge", headers=admin_headers
    )
    assert ack_resp.status_code == 200
    assert ack_resp.get_json()["alert"]["is_acknowledged"] is True


def test_simulated_cycle_marked_as_simulated(client, admin_headers):
    resp = client.post(
        "/api/monitoring/simulate-cycle",
        headers=admin_headers,
        json={"force_spike": False},
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["count"] > 0
    assert all(r["is_simulated"] is True for r in data["readings"])
    assert all(r["source_type"] == "SIMULATED" for r in data["readings"])


def test_reports_json_csv_and_pdf_exports(client, viewer_headers):
    for report_type in (
        "daily",
        "weekly",
        "monthly",
        "failed",
        "issues",
        "monitoring",
        "inspector_performance",
    ):
        resp = client.get(f"/api/reports/{report_type}", headers=viewer_headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert "rows" in body and "columns" in body

    csv_resp = client.get(
        "/api/reports/daily/export?format=csv", headers=viewer_headers
    )
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.content_type
    assert b"inspection_code" in csv_resp.data

    pdf_resp = client.get(
        "/api/reports/daily/export?format=pdf", headers=viewer_headers
    )
    assert pdf_resp.status_code == 200
    assert "application/pdf" in pdf_resp.content_type
    assert pdf_resp.data.startswith(b"%PDF")
