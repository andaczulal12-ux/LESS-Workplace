import secrets
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from backend import database, security
from backend.main import app
from backend.seed import seed_database
from backend.organization import seed_organization


TEST_PASSWORD = secrets.token_urlsafe(24)
TEST_SECRET = secrets.token_hex(32)


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "test_less.db"

    monkeypatch.setattr(database, "DB_PATH", test_db)
    monkeypatch.setattr(security, "SECRET_KEY", TEST_SECRET)
    monkeypatch.setenv("DEMO_USER_PASSWORD", TEST_PASSWORD)

    seed_database()
    seed_organization()

    with TestClient(app) as test_client:
        yield test_client


def login_as(client, username="aiko"):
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


def test_search_by_name(client):
    headers = login_as(client)

    response = client.get(
        "/employees",
        params={"search": "Zeynep"},
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["full_name"] == "Zeynep Yılmaz"


def test_search_by_position(client):
    headers = login_as(client)

    response = client.get(
        "/employees",
        params={"search": "Manager"},
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_department_filter(client):
    headers = login_as(client)

    response = client.get(
        "/employees",
        params={"department": "IT"},
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 3

    assert all(
        employee["department"] == "IT"
        for employee in response.json()
    )


def test_position_filter(client):
    headers = login_as(client)

    response = client.get(
        "/employees",
        params={"position": "Developer"},
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["full_name"] == "Aiko Tanaka"


def test_combined_filters(client):
    headers = login_as(client)

    response = client.get(
        "/employees",
        params={
            "department": "IT",
            "position": "Manager"
        },
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["full_name"] == "Zeynep Yılmaz"


def test_search_without_results(client):
    headers = login_as(client)

    response = client.get(
        "/employees",
        params={"search": "UnknownEmployee"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json() == []


def test_employee_profile(client):
    headers = login_as(client)

    response = client.get(
        "/employees/2",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Zeynep Yılmaz"


def test_employee_not_found(client):
    headers = login_as(client)

    response = client.get(
        "/employees/99999",
        headers=headers
    )

    assert response.status_code == 404


def test_profile_without_authentication(client):
    response = client.get("/employees/2")

    assert response.status_code == 401


def test_private_information_not_exposed(client):
    headers = login_as(client)

    response = client.get(
        "/employees/2",
        headers=headers
    )

    assert response.status_code == 200

    employee = response.json()

    assert "password_hash" not in employee
    assert "hourly_wage_cents" not in employee


def test_organization_chart(client):
    headers = login_as(client)

    response = client.get(
        "/organization",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 8

    employees = {
        employee["id"]: employee
        for employee in response.json()
    }

    assert employees[1]["manager_id"] is None
    assert employees[2]["manager_id"] == 1
    assert employees[6]["manager_id"] == 2


def test_organization_without_authentication(client):
    response = client.get("/organization")

    assert response.status_code == 401


def test_online_status(client):
    headers = login_as(client, "aiko")

    response = client.get(
        "/employees/6",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_offline_status(client):
    headers = login_as(client, "aiko")

    response = client.get(
        "/employees/2",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "offline"


def test_expired_presence(client):
    headers = login_as(client, "aiko")

    old_time = (
        datetime.now(timezone.utc)
        - timedelta(minutes=10)
    ).isoformat()

    connection = database.get_connection()

    try:
        connection.execute(
            """
            UPDATE user_presence
            SET last_seen = ?
            WHERE user_id = ?
            """,
            (old_time, 6)
        )

        connection.commit()

    finally:
        connection.close()

    response = client.get(
        "/employees/6",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "offline"


def test_heartbeat(client):
    headers = login_as(client)

    response = client.post(
        "/presence/heartbeat",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_heartbeat_without_authentication(client):
    response = client.post("/presence/heartbeat")

    assert response.status_code == 401