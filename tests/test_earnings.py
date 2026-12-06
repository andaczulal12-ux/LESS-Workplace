import secrets

import pytest

from fastapi.testclient import TestClient

from backend import database, security, attachments
from backend import time_tracking

from backend.main import app

from backend.seed import seed_database

from backend.seed_wages import seed_wages

from backend.earnings import (
    calculate_earnings,
    format_currency,
    get_hourly_wage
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
        "EarningsTest2026!"
    )

    seed_database()

    seed_wages()

    with TestClient(app) as test_client:

        yield test_client


def login_as(client, username="aiko"):

    response = client.post(
        "/auth/login",
        json={
            "email": f"{username}@less.example",
            "password": "EarningsTest2026!"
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


def create_shift(
    client,
    monkeypatch,
    headers,
    start,
    end
):

    set_time(monkeypatch, start)

    response = client.post(
        "/time/clock-in",
        headers=headers
    )

    assert response.status_code == 201

    set_time(monkeypatch, end)

    response = client.post(
        "/time/clock-out",
        headers=headers
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "seconds,wage,expected",
    [
        (3600, 2800, 2800),
        (28800, 2800, 22400),
        (29700, 2800, 23100),
        (1800, 2800, 1400),
        (900, 2800, 700),
        (0, 2800, 0),
        (3600, 0, 0),
        (1, 1800, 1),
        (1, 1799, 0),
        (1, 1801, 1)
    ]
)
def test_earnings_calculation(
    seconds,
    wage,
    expected
):

    assert calculate_earnings(
        seconds,
        wage
    ) == expected


@pytest.mark.parametrize(
    "seconds,wage",
    [
        (-1, 2800),
        (3600, -100)
    ]
)
def test_negative_values(seconds, wage):

    with pytest.raises(ValueError):

        calculate_earnings(
            seconds,
            wage
        )


@pytest.mark.parametrize(
    "cents,expected",
    [
        (2800, "28.00"),
        (2850, "28.50"),
        (1, "0.01"),
        (0, "0.00")
    ]
)
def test_currency_format(cents, expected):

    assert format_currency(cents) == expected


def test_hourly_rate(client):

    headers = login_as(client)

    response = client.get(
        "/earnings/hourly-rate",
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["hourly_wage_cents"] == 2800

    assert result["hourly_wage"] == "28.00"

    assert result["currency"] == "EUR"


def test_daily_earnings(client, monkeypatch):

    headers = login_as(client)

    create_shift(
        client,
        monkeypatch,
        headers,
        "2026-12-01T07:00:00+00:00",
        "2026-12-01T15:00:00+00:00"
    )

    response = client.get(
        "/earnings/daily?selected_date=2026-12-01",
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["working_seconds"] == 28800

    assert result["gross_earnings_cents"] == 22400

    assert result["gross_earnings"] == "224.00"

    assert result["is_estimate"] is True


def test_earnings_with_break(
    client,
    monkeypatch
):

    headers = login_as(client)

    set_time(
        monkeypatch,
        "2026-12-01T07:00:00+00:00"
    )

    client.post(
        "/time/clock-in",
        headers=headers
    )

    set_time(
        monkeypatch,
        "2026-12-01T11:00:00+00:00"
    )

    client.post(
        "/time/break/start",
        headers=headers
    )

    set_time(
        monkeypatch,
        "2026-12-01T11:45:00+00:00"
    )

    client.post(
        "/time/break/end",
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

    response = client.get(
        "/earnings/daily?selected_date=2026-12-01",
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["break_seconds"] == 2700

    assert result["working_seconds"] == 29700

    assert result["gross_earnings_cents"] == 23100


def test_monthly_earnings(client, monkeypatch):

    headers = login_as(client)

    for day in ["01", "02"]:

        create_shift(
            client,
            monkeypatch,
            headers,
            f"2026-12-{day}T07:00:00+00:00",
            f"2026-12-{day}T15:00:00+00:00"
        )

    response = client.get(
        "/earnings/monthly?year=2026&month=12",
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["working_seconds"] == 57600

    assert result["gross_earnings_cents"] == 44800


def test_month_boundary_earnings(
    client,
    monkeypatch
):

    headers = login_as(client)

    create_shift(
        client,
        monkeypatch,
        headers,
        "2026-11-30T21:00:00+00:00",
        "2026-12-01T05:00:00+00:00"
    )

    november = client.get(
        "/earnings/monthly?year=2026&month=11",
        headers=headers
    ).json()

    december = client.get(
        "/earnings/monthly?year=2026&month=12",
        headers=headers
    ).json()

    assert november["gross_earnings_cents"] == 5600

    assert december["gross_earnings_cents"] == 16800


def test_empty_earnings(client):

    headers = login_as(client)

    response = client.get(
        "/earnings/monthly?year=2026&month=12",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["gross_earnings_cents"] == 0


def test_earnings_history(client, monkeypatch):

    headers = login_as(client)

    create_shift(
        client,
        monkeypatch,
        headers,
        "2026-12-01T07:00:00+00:00",
        "2026-12-01T15:00:00+00:00"
    )

    response = client.get(
        "/earnings/history",
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_count"] == 1

    session = result["sessions"][0]

    assert session["gross_earnings_cents"] == 22400

    assert session["hourly_wage_cents"] == 2800


def test_history_pagination(client, monkeypatch):

    headers = login_as(client)

    for day in ["01", "02", "03"]:

        create_shift(
            client,
            monkeypatch,
            headers,
            f"2026-12-{day}T07:00:00+00:00",
            f"2026-12-{day}T15:00:00+00:00"
        )

    response = client.get(
        "/earnings/history?limit=2&offset=0",
        headers=headers
    )

    result = response.json()

    assert result["total_count"] == 3

    assert len(result["sessions"]) == 2

    assert result["has_more"] is True


def test_earnings_data_isolation(
    client,
    monkeypatch
):

    aiko = login_as(client, "aiko")

    lucas = login_as(client, "lucas")

    create_shift(
        client,
        monkeypatch,
        aiko,
        "2026-12-01T07:00:00+00:00",
        "2026-12-01T15:00:00+00:00"
    )

    response = client.get(
        "/earnings/history",
        headers=lucas
    )

    assert response.json()["total_count"] == 0

    response = client.get(
        "/earnings/hourly-rate?user_id=6",
        headers=lucas
    )

    assert response.status_code == 200

    assert response.json()["hourly_wage_cents"] == 2200


@pytest.mark.parametrize(
    "username,expected",
    [
        ("alexander", 6500),
        ("zeynep", 4200),
        ("priya", 3800),
        ("minjun", 3000),
        ("aiko", 2800)
    ]
)
def test_role_earnings_access(
    client,
    username,
    expected
):

    headers = login_as(client, username)

    response = client.get(
        "/earnings/hourly-rate?user_id=8",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["hourly_wage_cents"] == expected


@pytest.mark.parametrize(
    "endpoint",
    [
        "/earnings/hourly-rate",
        "/earnings/daily",
        "/earnings/monthly",
        "/earnings/history"
    ]
)
def test_authentication_required(
    client,
    endpoint
):

    response = client.get(endpoint)

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    [
        "/earnings/monthly?month=13",
        "/earnings/monthly?year=0",
        "/earnings/history?limit=0",
        "/earnings/history?limit=101",
        "/earnings/history?offset=-1",
        "/earnings/daily?selected_date=invalid"
    ]
)
def test_invalid_parameters(client, endpoint):

    headers = login_as(client)

    response = client.get(
        endpoint,
        headers=headers
    )

    assert response.status_code == 422


def test_wage_seed_does_not_overwrite(client):

    connection = database.get_connection()

    try:

        connection.execute(
            """
            UPDATE users
            SET hourly_wage_cents = 3500
            WHERE id = 6
            """
        )

        connection.commit()

    finally:

        connection.close()

    seed_wages()

    assert get_hourly_wage(6) == 3500


def test_missing_employee(client):

    with pytest.raises(LookupError):

        get_hourly_wage(999999)