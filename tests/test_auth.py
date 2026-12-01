import secrets
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from fastapi.testclient import TestClient

from backend import database, security
from backend.main import app
from backend.seed import seed_database


TEST_PASSWORD = secrets.token_urlsafe(24)
TEST_SECRET = secrets.token_hex(32)


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    test_db = tmp_path_factory.mktemp("database") / "test_less.db"

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(database, "DB_PATH", test_db)
        patch.setattr(security, "SECRET_KEY", TEST_SECRET)
        patch.setenv("DEMO_USER_PASSWORD", TEST_PASSWORD)

        seed_database()

        with TestClient(app) as test_client:
            yield test_client


def login_as(client, username):
    response = client.post(
        "/auth/login",
        json={
            "email": username + "@less.example",
            "password": TEST_PASSWORD
        }
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def test_successful_login(client):
    login_as(client, "zeynep")


def test_invalid_password(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "zeynep@less.example",
            "password": "wrong-password"
        }
    )

    assert response.status_code == 401


def test_current_user(client):
    headers = login_as(client, "zeynep")

    response = client.get(
        "/auth/me",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["role"] == "Manager"


def test_directory_without_login(client):
    response = client.get("/employees")

    assert response.status_code == 401


def test_employee_directory(client):
    headers = login_as(client, "aiko")

    response = client.get(
        "/employees",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 8


def test_employee_admin_access_denied(client):
    headers = login_as(client, "aiko")

    response = client.get(
        "/admin/users",
        headers=headers
    )

    assert response.status_code == 403


def test_admin_access(client):
    headers = login_as(client, "minjun")

    response = client.get(
        "/admin/users",
        headers=headers
    )

    assert response.status_code == 200


def test_ceo_overview(client):
    headers = login_as(client, "alexander")

    response = client.get(
        "/management/overview",
        headers=headers
    )

    assert response.status_code == 200


def test_manager_overview_denied(client):
    headers = login_as(client, "zeynep")

    response = client.get(
        "/management/overview",
        headers=headers
    )

    assert response.status_code == 403


def test_invalid_token(client):
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401


def test_expired_token(client):
    token = jwt.encode(
        {
            "sub": "2",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
        },
        TEST_SECRET,
        algorithm="HS256"
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401


def test_nonexistent_user(client):
    token = security.create_access_token(99999)

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401