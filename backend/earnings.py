from decimal import Decimal, ROUND_HALF_UP
from datetime import date

from backend.database import get_connection

from backend.time_overview import (
    get_daily_overview,
    get_monthly_overview
)


def get_hourly_wage(user_id: int):

    connection = get_connection()

    try:

        user = connection.execute(
            """
            SELECT hourly_wage_cents
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if user is None:

            raise LookupError(
                "Employee not found."
            )

        return user["hourly_wage_cents"]

    finally:

        connection.close()


def calculate_earnings(
    working_seconds: int,
    hourly_wage_cents: int
):

    if working_seconds < 0:

        raise ValueError(
            "Working seconds cannot be negative."
        )

    if hourly_wage_cents < 0:

        raise ValueError(
            "Hourly wage cannot be negative."
        )

    earnings = (
        Decimal(working_seconds)
        * Decimal(hourly_wage_cents)
        / Decimal(3600)
    )

    earnings_cents = int(
        earnings.quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )

    return earnings_cents


def format_currency(amount_cents: int):

    amount = (
        Decimal(amount_cents)
        / Decimal(100)
    )

    return f"{amount:.2f}"


def build_earnings_summary(
    working_seconds: int,
    hourly_wage_cents: int
):

    earnings_cents = calculate_earnings(
        working_seconds,
        hourly_wage_cents
    )

    return {

        "currency": "EUR",

        "hourly_wage_cents": hourly_wage_cents,

        "hourly_wage": format_currency(
            hourly_wage_cents
        ),

        "gross_earnings_cents": earnings_cents,

        "gross_earnings": format_currency(
            earnings_cents
        ),

        "is_estimate": True
    }


def get_daily_earnings(
    user_id: int,
    selected_date: date | None = None
):

    hourly_wage = get_hourly_wage(
        user_id
    )

    overview = get_daily_overview(
        user_id,
        selected_date
    )

    earnings = build_earnings_summary(
        overview["working_seconds"],
        hourly_wage
    )

    return {
        **overview,
        **earnings
    }


def get_monthly_earnings(
    user_id: int,
    year: int | None = None,
    month: int | None = None
):

    hourly_wage = get_hourly_wage(
        user_id
    )

    overview = get_monthly_overview(
        user_id,
        year,
        month
    )

    earnings = build_earnings_summary(
        overview["working_seconds"],
        hourly_wage
    )

    return {
        **overview,
        **earnings
    }