from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo

from backend.database import get_connection
from backend.time_calculations import (
    calculate_session_duration,
    format_duration
)


COMPANY_TIMEZONE = ZoneInfo("Europe/Berlin")


def get_period_overview(
    user_id: int,
    period_start,
    period_end
):

    connection = get_connection()

    try:
        connection.execute("BEGIN")

        now = datetime.now(timezone.utc)

        sessions = connection.execute(
            """
            SELECT *
            FROM work_sessions
            WHERE user_id = ?
              AND clock_in < ?
              AND (
                  clock_out IS NULL
                  OR clock_out > ?
              )
            ORDER BY clock_in
            """,
            (
                user_id,
                period_end.isoformat(),
                period_start.isoformat()
            )
        ).fetchall()

        total_seconds = 0
        break_seconds = 0
        working_seconds = 0

        for session in sessions:

            breaks = connection.execute(
                """
                SELECT *
                FROM work_breaks
                WHERE session_id = ?
                ORDER BY break_start
                """,
                (session["id"],)
            ).fetchall()

            duration = calculate_session_duration(
                session,
                breaks,
                now=now,
                period_start=period_start,
                period_end=period_end
            )

            total_seconds += duration["total_seconds"]

            break_seconds += duration["break_seconds"]

            working_seconds += duration["working_seconds"]

        return {
            "total_sessions": len(sessions),

            "total_seconds": total_seconds,

            "break_seconds": break_seconds,

            "working_seconds": working_seconds,

            "total_duration": format_duration(
                total_seconds
            ),

            "break_duration": format_duration(
                break_seconds
            ),

            "working_duration": format_duration(
                working_seconds
            )
        }

    finally:
        connection.close()


def get_daily_overview(
    user_id: int,
    selected_date: date | None = None
):

    if selected_date is None:

        selected_date = datetime.now(
            COMPANY_TIMEZONE
        ).date()

    start_local = datetime.combine(
        selected_date,
        datetime.min.time(),
        tzinfo=COMPANY_TIMEZONE
    )

    end_local = datetime.combine(
        selected_date + timedelta(days=1),
        datetime.min.time(),
        tzinfo=COMPANY_TIMEZONE
    )

    period_start = start_local.astimezone(
        timezone.utc
    )

    period_end = end_local.astimezone(
        timezone.utc
    )

    overview = get_period_overview(
        user_id,
        period_start,
        period_end
    )

    return {
        "date": selected_date.isoformat(),

        "timezone": "Europe/Berlin",

        **overview
    }


def get_monthly_overview(
    user_id: int,
    year: int | None = None,
    month: int | None = None
):

    today = datetime.now(
        COMPANY_TIMEZONE
    )

    if year is None:
        year = today.year

    if month is None:
        month = today.month

    if not 1 <= month <= 12:

        raise ValueError("Invalid month.")

    if not 1 <= year <= 9998:

        raise ValueError("Invalid year.")

    start_local = datetime(
        year,
        month,
        1,
        tzinfo=COMPANY_TIMEZONE
    )

    if month == 12:

        end_local = datetime(
            year + 1,
            1,
            1,
            tzinfo=COMPANY_TIMEZONE
        )

    else:

        end_local = datetime(
            year,
            month + 1,
            1,
            tzinfo=COMPANY_TIMEZONE
        )

    period_start = start_local.astimezone(
        timezone.utc
    )

    period_end = end_local.astimezone(
        timezone.utc
    )

    overview = get_period_overview(
        user_id,
        period_start,
        period_end
    )

    return {
        "year": year,

        "month": month,

        "timezone": "Europe/Berlin",

        **overview
    }