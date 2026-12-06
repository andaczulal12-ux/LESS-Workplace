import secrets

import pytest

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from backend import database, security, time_tracking

from backend.main import app

from backend.seed import seed_database


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test_less.db"
    )

    monkeypatch.setattr(
        security,
        "SECRET_KEY",
        secrets.token_hex(32)
    )

    from backend import attachments

    monkeypatch.setattr(
        attachments,
        "STORAGE_PATH",
        tmp_path / "attachments"
    )

    monkeypatch.setenv(
        "DEMO_USER_PASSWORD",
        "TimeTest2026!"
    )

    seed_database()

    with TestClient(app) as test_client:

        yield test_client


def login_as(client, username):

    response = client.post(
        "/auth/login",
        json={
            "email": f"{username}@less.example",
            "password": "TimeTest2026!"
        }
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def set_time(monkeypatch, timestamp):

    monkeypatch.setattr(
        time_tracking,
        "current_timestamp",
        lambda: timestamp
    )


def test_clock_in(client):

    headers = login_as(client, "aiko")

    response = client.post(
        "/time/clock-in",
        headers=headers
    )

    assert response.status_code == 201
    assert response.json()["user_id"] == 6
    assert response.json()["clock_out"] is None


def test_duplicate_clock_in(client):

    headers = login_as(client, "aiko")

    client.post("/time/clock-in", headers=headers)

    response = client.post(
        "/time/clock-in",
        headers=headers
    )

    assert response.status_code == 409


def test_clock_out(client):

    headers = login_as(client, "aiko")

    client.post("/time/clock-in", headers=headers)

    response = client.post(
        "/time/clock-out",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["clock_out"] is not None


def test_clock_out_without_clock_in(client):

    headers = login_as(client, "aiko")

    response = client.post(
        "/time/clock-out",
        headers=headers
    )

    assert response.status_code == 409


def test_start_break(client):

    headers = login_as(client, "aiko")

    client.post("/time/clock-in", headers=headers)

    response = client.post(
        "/time/break/start",
        headers=headers
    )

    assert response.status_code == 201
    assert response.json()["break_end"] is None


def test_break_without_clock_in(client):

    headers = login_as(client, "aiko")

    response = client.post(
        "/time/break/start",
        headers=headers
    )

    assert response.status_code == 409


def test_duplicate_break(client):

    headers = login_as(client, "aiko")

    client.post("/time/clock-in", headers=headers)

    client.post("/time/break/start", headers=headers)

    response = client.post(
        "/time/break/start",
        headers=headers
    )

    assert response.status_code == 409


def test_end_break(client):

    headers = login_as(client, "aiko")

    client.post("/time/clock-in", headers=headers)

    client.post("/time/break/start", headers=headers)

    response = client.post(
        "/time/break/end",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["break_end"] is not None


def test_end_break_without_active_break(client):

    headers = login_as(client, "aiko")

    client.post("/time/clock-in", headers=headers)

    response = client.post(
        "/time/break/end",
        headers=headers
    )

    assert response.status_code == 409


def test_work_status(client):

    headers = login_as(client, "aiko")

    response = client.get(
        "/time/status",
        headers=headers
    )

    assert response.json()["status"] == "not_working"

    client.post("/time/clock-in", headers=headers)

    response = client.get(
        "/time/status",
        headers=headers
    )

    assert response.json()["status"] == "working"

    client.post("/time/break/start", headers=headers)

    response = client.get(
        "/time/status",
        headers=headers
    )

    assert response.json()["status"] == "on_break"

    client.post("/time/break/end", headers=headers)

    response = client.get(
        "/time/status",
        headers=headers
    )

    assert response.json()["status"] == "working"

    client.post("/time/clock-out", headers=headers)

    response = client.get(
        "/time/status",
        headers=headers
    )

    assert response.json()["status"] == "not_working"


def test_automatic_break_end(client):

    headers = login_as(client, "aiko")

    client.post("/time/clock-in", headers=headers)

    client.post("/time/break/start", headers=headers)

    client.post("/time/clock-out", headers=headers)

    response = client.get(
        "/time/history",
        headers=headers
    )

    session = response.json()["sessions"][0]

    assert session["breaks"][0]["break_end"] is not None
    assert session["status"] == "completed"


def test_working_time_calculation(client, monkeypatch):

    headers = login_as(client, "aiko")

    set_time(monkeypatch, "2026-12-01T07:00:00+00:00")

    response = client.post(
        "/time/clock-in",
        headers=headers
    )

    session_id = response.json()["id"]

    set_time(monkeypatch, "2026-12-01T11:00:00+00:00")

    client.post("/time/break/start", headers=headers)

    set_time(monkeypatch, "2026-12-01T11:45:00+00:00")

    client.post("/time/break/end", headers=headers)

    set_time(monkeypatch, "2026-12-01T16:00:00+00:00")

    client.post("/time/clock-out", headers=headers)

    response = client.get(
        f"/time/sessions/{session_id}",
        headers=headers
    )

    result = response.json()

    assert response.status_code == 200
    assert result["total_seconds"] == 32400
    assert result["break_seconds"] == 2700
    assert result["working_seconds"] == 29700
    assert result["working_duration"] == "08:15:00"


def test_multiple_breaks(client, monkeypatch):

    headers = login_as(client, "aiko")

    set_time(monkeypatch, "2026-12-01T07:00:00+00:00")

    client.post("/time/clock-in", headers=headers)

    set_time(monkeypatch, "2026-12-01T09:00:00+00:00")

    client.post("/time/break/start", headers=headers)

    set_time(monkeypatch, "2026-12-01T09:15:00+00:00")

    client.post("/time/break/end", headers=headers)

    set_time(monkeypatch, "2026-12-01T12:00:00+00:00")

    client.post("/time/break/start", headers=headers)

    set_time(monkeypatch, "2026-12-01T12:30:00+00:00")

    client.post("/time/break/end", headers=headers)

    set_time(monkeypatch, "2026-12-01T16:00:00+00:00")

    client.post("/time/clock-out", headers=headers)

    response = client.get(
        "/time/history",
        headers=headers
    )

    session = response.json()["sessions"][0]

    assert session["break_count"] == 2
    assert session["break_seconds"] == 2700
    assert session["working_seconds"] == 29700


def test_daily_overview(client, monkeypatch):

    headers = login_as(client, "aiko")

    set_time(monkeypatch, "2026-12-01T07:00:00+00:00")

    client.post("/time/clock-in", headers=headers)

    set_time(monkeypatch, "2026-12-01T15:00:00+00:00")

    client.post("/time/clock-out", headers=headers)

    response = client.get(
        "/time/daily?selected_date=2026-12-01",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["working_seconds"] == 28800


def test_monthly_overview(client, monkeypatch):

    headers = login_as(client, "aiko")

    for day in ["01", "02"]:

        set_time(
            monkeypatch,
            f"2026-12-{day}T07:00:00+00:00"
        )

        client.post("/time/clock-in", headers=headers)

        set_time(
            monkeypatch,
            f"2026-12-{day}T15:00:00+00:00"
        )

        client.post("/time/clock-out", headers=headers)

    response = client.get(
        "/time/monthly?year=2026&month=12",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["working_seconds"] == 57600
    assert response.json()["working_duration"] == "16:00:00"


def test_overnight_shift(client, monkeypatch):

    headers = login_as(client, "aiko")

    # 22:00 in Germany

    set_time(monkeypatch, "2026-12-01T21:00:00+00:00")

    client.post("/time/clock-in", headers=headers)

    # 06:00 in Germany

    set_time(monkeypatch, "2026-12-02T05:00:00+00:00")

    client.post("/time/clock-out", headers=headers)

    first_day = client.get(
        "/time/daily?selected_date=2026-12-01",
        headers=headers
    ).json()

    second_day = client.get(
        "/time/daily?selected_date=2026-12-02",
        headers=headers
    ).json()

    assert first_day["working_seconds"] == 7200
    assert second_day["working_seconds"] == 21600


def test_daylight_saving_time(client, monkeypatch):

    headers = login_as(client, "aiko")

    set_time(monkeypatch, "2026-03-29T00:00:00+00:00")

    client.post("/time/clock-in", headers=headers)

    set_time(monkeypatch, "2026-03-29T03:00:00+00:00")

    client.post("/time/clock-out", headers=headers)

    response = client.get(
        "/time/daily?selected_date=2026-03-29",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["working_seconds"] == 10800


def test_history_pagination(client):

    headers = login_as(client, "aiko")

    for _ in range(3):

        client.post("/time/clock-in", headers=headers)

        client.post("/time/clock-out", headers=headers)

    response = client.get(
        "/time/history?limit=2&offset=0",
        headers=headers
    )

    result = response.json()

    assert result["total_count"] == 3
    assert len(result["sessions"]) == 2
    assert result["has_more"] is True

    response = client.get(
        "/time/history?limit=2&offset=2",
        headers=headers
    )

    assert len(response.json()["sessions"]) == 1
    assert response.json()["has_more"] is False


def test_employee_data_isolation(client):

    aiko = login_as(client, "aiko")

    lucas = login_as(client, "lucas")

    response = client.post(
        "/time/clock-in",
        headers=aiko
    )

    session_id = response.json()["id"]

    response = client.get(
        f"/time/sessions/{session_id}",
        headers=lucas
    )

    assert response.status_code == 404

    response = client.get(
        "/time/history",
        headers=lucas
    )

    assert response.json()["total_count"] == 0


def test_manager_team_access(client):

    aiko = login_as(client, "aiko")

    manager = login_as(client, "zeynep")

    client.post("/time/clock-in", headers=aiko)

    response = client.get(
        "/time/employees/6/history",
        headers=manager
    )

    assert response.status_code == 200
    assert response.json()["total_count"] == 1


def test_manager_other_team_denied(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/time/employees/8/history",
        headers=headers
    )

    assert response.status_code == 403


def test_ceo_company_access(client):

    headers = login_as(client, "alexander")

    response = client.get(
        "/time/employees/6/history",
        headers=headers
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "username",
    ["minjun", "lucas", "priya"]
)
def test_unauthorized_employee_access(client, username):

    headers = login_as(client, username)

    response = client.get(
        "/time/employees/6/history",
        headers=headers
    )

    assert response.status_code == 403


def test_clock_in_identity_protection(client):

    headers = login_as(client, "aiko")

    response = client.post(
        "/time/clock-in",
        headers=headers,
        json={"user_id": 8}
    )

    assert response.status_code == 201
    assert response.json()["user_id"] == 6


def test_invalid_month(client):

    headers = login_as(client, "aiko")

    response = client.get(
        "/time/monthly?year=2026&month=13",
        headers=headers
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "method, endpoint",
    [
        ("POST", "/time/clock-in"),
        ("POST", "/time/clock-out"),
        ("POST", "/time/break/start"),
        ("POST", "/time/break/end"),
        ("GET", "/time/status"),
        ("GET", "/time/daily"),
        ("GET", "/time/monthly"),
        ("GET", "/time/history"),
        ("GET", "/time/sessions/1"),
        ("GET", "/time/employees/6/history")
    ]
)
def test_authentication_required(client, method, endpoint):

    response = client.request(method, endpoint)

    assert response.status_code == 401