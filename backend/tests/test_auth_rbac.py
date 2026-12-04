"""Tests for authentication, token revocation, password reset, and backend RBAC enforcement."""


def test_login_invalid_credentials(client):
    resp = client.post(
        "/api/auth/login",
        json={"email": "admin@smartmonitor.io", "password": "WrongPassword!"},
    )
    assert resp.status_code == 401


def test_register_assigns_viewer_role_only(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": "newviewer@smartmonitor.io",
            "username": "newviewer",
            "full_name": "New Viewer",
            "password": "ViewerPassword123!",
            "role": "ADMIN",  # Must be ignored by backend security
        },
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["user"]["role"] == "VIEWER"


def test_forgot_and_reset_password_flow(client):
    forgot = client.post(
        "/api/auth/forgot-password",
        json={"email": "viewer@smartmonitor.io"},
    )
    assert forgot.status_code == 200
    token = forgot.get_json().get("demo_reset_token")
    assert token

    reset = client.post(
        "/api/auth/reset-password",
        json={"token": token, "new_password": "NewViewerPass123!"},
    )
    assert reset.status_code == 200

    login_new = client.post(
        "/api/auth/login",
        json={"email": "viewer@smartmonitor.io", "password": "NewViewerPass123!"},
    )
    assert login_new.status_code == 200

    # Restore original demo password for subsequent tests
    headers = {"Authorization": f"Bearer {login_new.get_json()['access_token']}"}
    restore = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={"current_password": "NewViewerPass123!", "new_password": "Viewer@123"},
    )
    assert restore.status_code == 200


def test_logout_revokes_token(client, viewer_headers):
    me_before = client.get("/api/auth/me", headers=viewer_headers)
    assert me_before.status_code == 200

    logout = client.post("/api/auth/logout", headers=viewer_headers)
    assert logout.status_code == 200

    me_after = client.get("/api/auth/me", headers=viewer_headers)
    assert me_after.status_code == 401


def test_rbac_enforcement_across_roles(client, admin_headers, inspector_headers, viewer_headers):
    # VIEWER cannot create location, inspection, or issue
    assert (
        client.post(
            "/api/locations",
            headers=viewer_headers,
            json={"name": "X", "code": "LOC-X", "address": "123 St"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/issues",
            headers=viewer_headers,
            json={"title": "X", "description": "Desc", "location_id": 1},
        ).status_code
        == 403
    )

    # INSPECTOR cannot create users or locations
    assert (
        client.post(
            "/api/users",
            headers=inspector_headers,
            json={
                "email": "u@x.io",
                "username": "ux",
                "full_name": "U X",
                "password": "Password123!",
                "role": "ADMIN",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/locations",
            headers=inspector_headers,
            json={"name": "X", "code": "LOC-X", "address": "123 St"},
        ).status_code
        == 403
    )

    # ADMIN can list users
    assert client.get("/api/users", headers=admin_headers).status_code == 200
