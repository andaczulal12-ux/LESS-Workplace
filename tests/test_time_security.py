import secrets

import pytest

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from backend import database, security, attachments
from backend import time_tracking

from backend.main import app

from backend.seed import seed_database

from backend.time_calculations import (
    parse_timestamp,
    calculate_session_duration
)


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test_less.db"
    )

    monkeypatch.setattr(
        attachments,
        "STORAGE_PATH",
        tmp_path / "attachments"
    )

    monkeypatch.setattr(
        security,
        "SECRET_KEY",
        secrets.token_hex(32)
    )

    monkeypatch.setenv(
        "DEMO_USER_PASSWORD",
        "TimeSecurity2026!"
    )

    seed_database()

    with TestClient(app) as test_client:

        yield test_client


def login_as(client, username="aiko"):

    response = client.post(
        "/auth/login",
        json={
            "email": f"{username}@less.example",
            "password": "TimeSecurity2026!"
        }
    )

    assert response.status_code == 200

    return {
        "Authorization":
            f"Bearer {response.json()['access_token']}"
    }


def set_time(monkeypatch, timestamp):

    monkeypatch.setattr(
        time_tracking,
        "current_timestamp",
        lambda: timestamp
    )


def test_naive_timestamp_normalization():

    result = parse_timestamp(
        "2026-12-01T08:00:00"
    )

    assert result.tzinfo == timezone.utc

    assert result.hour == 8


def test_timezone_normalization():

    result = parse_timestamp(
        "2026-12-01T09:00:00+01:00"
    )

    assert result.hour == 8

    assert result.tzinfo == timezone.utc


def test_overlapping_breaks():

    session = {
        "clock_in": "2026-12-01T08:00:00+00:00",
        "clock_out": "2026-12-01T16:00:00+00:00"
    }

    breaks = [
        {
            "break_start": "2026-12-01T12:00:00+00:00",
            "break_end": "2026-12-01T12:30:00+00:00"
        },
        {
            "break_start": "2026-12-01T12:15:00+00:00",
            "break_end": "2026-12-01T12:45:00+00:00"
        }
    ]

    result = calculate_session_duration(
        session,
        breaks
    )

    assert result["break_seconds"] == 2700

    assert result["working_seconds"] == 26100


def test_clock_out_before_clock_in(
    client,
    monkeypatch
):

    headers = login_as(client)

    set_time(
        monkeypatch,
        "2026-12-01T08:00:00+00:00"
    )

    client.post(
        "/time/clock-in",
        headers=headers
    )

    set_time(
        monkeypatch,
        "2026-12-01T07:00:00+00:00"
    )

    response = client.post(
        "/time/clock-out",
        headers=headers
    )

    assert response.status_code == 409

    status = client.get(
        "/time/status",
        headers=headers
    ).json()

    assert status["status"] == "working"


def test_break_before_clock_in(
    client,
    monkeypatch
):

    headers = login_as(client)

    set_time(
        monkeypatch,
        "2026-12-01T08:00:00+00:00"
    )

    client.post(
        "/time/clock-in",
        headers=headers
    )

    set_time(
        monkeypatch,
        "2026-12-01T07:00:00+00:00"
    )

    response = client.post(
        "/time/break/start",
        headers=headers
    )

    assert response.status_code == 409


def test_break_end_before_break_start(
    client,
    monkeypatch
):

    headers = login_as(client)

    set_time(
        monkeypatch,
        "2026-12-01T08:00:00+00:00"
    )

    client.post(
        "/time/clock-in",
        headers=headers
    )

    set_time(
        monkeypatch,
        "2026-12-01T12:00:00+00:00"
    )

    client.post(
        "/time/break/start",
        headers=headers
    )

    set_time(
        monkeypatch,
        "2026-12-01T11:00:00+00:00"
    )

    response = client.post(
        "/time/break/end",
        headers=headers
    )

    assert response.status_code == 409

    status = client.get(
        "/time/status",
        headers=headers
    ).json()

    assert status["status"] == "on_break"


def test_overlapping_sessions_prevented(
    client,
    monkeypatch
):

    headers = login_as(client)

    set_time(
        monkeypatch,
        "2026-12-01T08:00:00+00:00"
    )

    client.post(
        "/time/clock-in",
        headers=headers
    )

    set_time(
        monkeypatch,
        "2026-12-01T16:00:00+00:00"
    )

    client.post(
        "/time/clock-out",
        headers=headers
    )

    set_time(
        monkeypatch,
        "2026-12-01T15:00:00+00:00"
    )

    response = client.post(
        "/time/clock-in",
        headers=headers
    )

    assert response.status_code == 409


def test_active_session_calculation():

    session = {
        "clock_in": "2026-12-01T08:00:00+00:00",
        "clock_out": None
    }

    now = datetime(
        2026, 12, 1, 12, 0,
        tzinfo=timezone.utc
    )

    result = calculate_session_duration(
        session,
        [],
        now=now
    )

    assert result["working_seconds"] == 14400


def test_active_break_calculation():

    session = {
        "clock_in": "2026-12-01T08:00:00+00:00",
        "clock_out": None
    }

    breaks = [
        {
            "break_start": "2026-12-01T12:00:00+00:00",
            "break_end": None
        }
    ]

    now = datetime(
        2026, 12, 1, 12, 30,
        tzinfo=timezone.utc
    )

    result = calculate_session_duration(
        session,
        breaks,
        now=now
    )

    assert result["break_seconds"] == 1800

    assert result["working_seconds"] == 14400


def test_month_boundary(
    client,
    monkeypatch
):

    headers = login_as(client)

    set_time(
        monkeypatch,
        "2026-11-30T21:00:00+00:00"
    )

    client.post(
        "/time/clock-in",
        headers=headers
    )

    set_time(
        monkeypatch,
        "2026-12-01T05:00:00+00:00"
    )

    client.post(
        "/time/clock-out",
        headers=headers
    )

    november = client.get(
        "/time/monthly?year=2026&month=11",
        headers=headers
    ).json()

    december = client.get(
        "/time/monthly?year=2026&month=12",
        headers=headers
    ).json()

    assert november["working_seconds"] == 7200

    assert december["working_seconds"] == 21600


def test_integrity_error_handling(
    client
):

    headers = login_as(client)

    connection = database.get_connection()

    try:

        connection.executescript("""
            CREATE TRIGGER reject_work_session
            BEFORE INSERT ON work_sessions
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Test integrity conflict'
                );
            END;
        """)

        connection.commit()

    finally:

        connection.close()

    response = client.post(
        "/time/clock-in",
        headers=headers
    )

    assert response.status_code == 409

    history = client.get(
        "/time/history",
        headers=headers
    ).json()

    assert history["total_count"] == 0
    