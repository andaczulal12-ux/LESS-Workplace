from datetime import datetime

import pytest

from backend import time_overview
from backend import time_history

from test_earnings import (
    client,
    login_as,
    set_time
)


class FrozenDateTime(datetime):

    @classmethod
    def now(cls, tz=None):

        fixed_time = datetime.fromisoformat(
            "2026-12-01T11:00:00+00:00"
        )

        if tz is None:

            return fixed_time.replace(
                tzinfo=None
            )

        return fixed_time.astimezone(tz)


@pytest.fixture
def frozen_time(monkeypatch):

    monkeypatch.setattr(
        time_overview,
        "datetime",
        FrozenDateTime
    )

    monkeypatch.setattr(
        time_history,
        "datetime",
        FrozenDateTime
    )


@pytest.mark.parametrize(
    "endpoint",
    [
        "/earnings/daily?selected_date=2026-12-01",
        "/earnings/monthly?year=2026&month=12",
        "/earnings/history"
    ]
)
def test_active_shift_earnings(
    client,
    monkeypatch,
    frozen_time,
    endpoint
):

    headers = login_as(client)

    set_time(
        monkeypatch,
        "2026-12-01T07:00:00+00:00"
    )

    response = client.post(
        "/time/clock-in",
        headers=headers
    )

    assert response.status_code == 201

    response = client.get(
        endpoint,
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    if "sessions" in result:

        result = result["sessions"][0]

    assert result["working_seconds"] == 14400

    assert result["gross_earnings_cents"] == 11200


@pytest.mark.parametrize(
    "endpoint",
    [
        "/earnings/daily?selected_date=2026-12-01",
        "/earnings/monthly?year=2026&month=12",
        "/earnings/history"
    ]
)
def test_active_break_earnings(
    client,
    monkeypatch,
    frozen_time,
    endpoint
):

    headers = login_as(client)

    set_time(
        monkeypatch,
        "2026-12-01T07:00:00+00:00"
    )

    response = client.post(
        "/time/clock-in",
        headers=headers
    )

    assert response.status_code == 201

    set_time(
        monkeypatch,
        "2026-12-01T10:30:00+00:00"
    )

    response = client.post(
        "/time/break/start",
        headers=headers
    )

    assert response.status_code == 201

    response = client.get(
        endpoint,
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    if "sessions" in result:

        result = result["sessions"][0]

    assert result["break_seconds"] == 1800

    assert result["working_seconds"] == 12600

    assert result["gross_earnings_cents"] == 9800


@pytest.mark.parametrize(
    "username",
    [
        "alexander",
        "zeynep",
        "priya",
        "minjun",
        "aiko"
    ]
)
def test_salary_not_exposed_in_directory(
    client,
    username
):

    headers = login_as(
        client,
        username
    )

    response = client.get(
        "/employees",
        headers=headers
    )

    assert response.status_code == 200

    for employee in response.json():

        assert "hourly_wage" not in employee

        assert "hourly_wage_cents" not in employee

        assert "gross_earnings" not in employee

        assert "gross_earnings_cents" not in employee