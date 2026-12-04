"""Tests for locations, assets, inspections, checklist validation, file upload, and issue lifecycle."""

import io
from datetime import date, timedelta


# Minimal valid 1x1 PNG binary
VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc`\x00\x00\x00\x02"
    b"\x00\x01\xe2!\xbc3\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_location_and_asset_crud(client, admin_headers):
    create_loc = client.post(
        "/api/locations",
        headers=admin_headers,
        json={
            "name": "South Turbine Hall",
            "code": "LOC-STH-99",
            "address": "990 Energy Way",
            "facility_type": "Power Plant",
            "latitude": 41.8781,
            "longitude": -87.6298,
        },
    )
    assert create_loc.status_code == 201
    loc_id = create_loc.get_json()["location"]["id"]

    create_asset = client.post(
        "/api/assets",
        headers=admin_headers,
        json={
            "location_id": loc_id,
            "name": "Steam Turbine T9",
            "asset_tag": "AST-ST-909",
            "category": "Turbine",
            "has_pressure_sensor": True,
        },
    )
    assert create_asset.status_code == 201

    upd_loc = client.put(
        f"/api/locations/{loc_id}",
        headers=admin_headers,
        json={"status": "Maintenance"},
    )
    assert upd_loc.status_code == 200
    assert upd_loc.get_json()["location"]["status"] == "Maintenance"

    # Clean delete works when no inspections/issues reference it
    del_loc = client.delete(f"/api/locations/{loc_id}", headers=admin_headers)
    assert del_loc.status_code == 200


def test_inspection_lifecycle_fail_requires_remark_and_evidence_upload(
    client, admin_headers, inspector_headers
):
    # Find inspector1 user id
    users_resp = client.get("/api/users?role=INSPECTOR", headers=admin_headers)
    inspector1 = next(
        u for u in users_resp.get_json()["users"] if u["username"] == "inspector1"
    )

    # Create inspection assigned to inspector1
    create_resp = client.post(
        "/api/inspections",
        headers=admin_headers,
        json={
            "title": "Pytest Automated Safety Audit",
            "location_id": 1,
            "asset_id": 1,
            "template_id": 1,
            "inspector_id": inspector1["id"],
            "scheduled_date": date.today().isoformat(),
            "priority": "High",
        },
    )
    assert create_resp.status_code == 201
    insp = create_resp.get_json()["inspection"]
    insp_id = insp["id"]
    results = insp["results"]
    assert len(results) >= 2

    # Start inspection
    start_resp = client.post(
        f"/api/inspections/{insp_id}/start", headers=inspector_headers
    )
    assert start_resp.status_code == 200
    assert start_resp.get_json()["inspection"]["status"] == "In Progress"

    # Upload valid image evidence for item 0
    upload_resp = client.post(
        f"/api/inspections/{insp_id}/results/{results[0]['id']}/upload",
        headers=inspector_headers,
        data={"file": (io.BytesIO(VALID_PNG_BYTES), "evidence.png")},
        content_type="multipart/form-data",
    )
    assert upload_resp.status_code == 200
    evidence_path = upload_resp.get_json()["evidence_path"]
    assert evidence_path.startswith("inspections/")

    # Protected image endpoint requires auth and serves uploaded PNG via query token
    unauth_img = client.get(f"/api/uploads/{evidence_path}")
    assert unauth_img.status_code == 401
    token = inspector_headers["Authorization"].split(" ", 1)[1]
    auth_img = client.get(f"/api/uploads/{evidence_path}?token={token}")
    assert auth_img.status_code == 200
    assert auth_img.data == VALID_PNG_BYTES

    # Verify database-backed file storage mode (used on Vercel serverless)
    prev_mode = client.application.config.get("FILE_STORAGE_MODE")
    client.application.config["FILE_STORAGE_MODE"] = "database"
    try:
        db_upload = client.post(
            f"/api/inspections/{insp_id}/results/{results[1]['id']}/upload",
            headers=inspector_headers,
            data={"file": (io.BytesIO(VALID_PNG_BYTES), "db_evidence.png")},
            content_type="multipart/form-data",
        )
        assert db_upload.status_code == 200
        db_path = db_upload.get_json()["evidence_path"]
        db_img = client.get(f"/api/uploads/{db_path}?token={token}")
        assert db_img.status_code == 200
        assert db_img.data == VALID_PNG_BYTES
    finally:
        client.application.config["FILE_STORAGE_MODE"] = prev_mode

    # Invalid non-image upload must be rejected
    bad_upload = client.post(
        f"/api/inspections/{insp_id}/results/{results[0]['id']}/upload",
        headers=inspector_headers,
        data={"file": (io.BytesIO(b"not an image"), "bad.png")},
        content_type="multipart/form-data",
    )
    assert bad_upload.status_code == 400

    # Marking Fail WITHOUT remark must return 400
    fail_no_remark = client.post(
        f"/api/inspections/{insp_id}/complete",
        headers=inspector_headers,
        json={
            "results": [
                {"id": r["id"], "result": "Fail" if idx == 0 else "Pass", "remarks": ""}
                for idx, r in enumerate(results)
            ]
        },
    )
    assert fail_no_remark.status_code == 400

    # Marking Fail WITH remark succeeds and generates alert
    complete_resp = client.post(
        f"/api/inspections/{insp_id}/complete",
        headers=inspector_headers,
        json={
            "overall_remarks": "One item failed during automated test.",
            "results": [
                {
                    "id": r["id"],
                    "result": "Fail" if idx == 0 else "Pass",
                    "remarks": "Seal leak detected" if idx == 0 else "OK",
                }
                for idx, r in enumerate(results)
            ],
        },
    )
    assert complete_resp.status_code == 200
    assert complete_resp.get_json()["inspection"]["status"] == "Completed"


def test_issue_lifecycle_and_history(client, admin_headers, inspector_headers):
    create_resp = client.post(
        "/api/issues",
        headers=inspector_headers,
        json={
            "title": "Coolant line condensation leak",
            "description": "Minor pooling under valve manifold.",
            "category": "Plumbing / Coolant",
            "severity": "High",
            "location_id": 1,
            "due_date": (date.today() + timedelta(days=5)).isoformat(),
        },
    )
    assert create_resp.status_code == 201
    issue_id = create_resp.get_json()["issue"]["id"]

    # Update status to Resolved and verify history recorded
    upd_resp = client.put(
        f"/api/issues/{issue_id}",
        headers=admin_headers,
        json={"status": "Resolved", "comment": "Tightened flange bolts."},
    )
    assert upd_resp.status_code == 200
    issue_data = upd_resp.get_json()["issue"]
    assert issue_data["status"] == "Resolved"
    assert len(issue_data["history"]) >= 2
    assert issue_data["history"][0]["new_value"] == "Resolved"
