"""Pytest fixtures for Smart Real-Time Monitoring & Inspection App."""

import os
import pytest
from app import create_app
from app.extensions import db
from app.services.seed_service import seed_database


@pytest.fixture(scope="session")
def app():
    os.environ["FLASK_ENV"] = "testing"
    flask_app = create_app("testing")
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
        seed_database()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def login_and_get_headers(client, identifier: str, password: str) -> dict:
    resp = client.post(
        "/api/auth/login",
        json={"email": identifier, "password": password},
    )
    assert resp.status_code == 200, resp.get_json()
    token = resp.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client):
    return login_and_get_headers(client, "admin@smartmonitor.io", "Admin@123")


@pytest.fixture()
def inspector_headers(client):
    return login_and_get_headers(client, "inspector1@smartmonitor.io", "Inspector@123")


@pytest.fixture()
def viewer_headers(client):
    return login_and_get_headers(client, "viewer@smartmonitor.io", "Viewer@123")
