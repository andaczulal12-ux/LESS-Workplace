from backend.time_history import get_work_history

from backend.earnings import (
    get_hourly_wage,
    build_earnings_summary
)


def get_earnings_history(
    user_id: int,
    limit: int = 50,
    offset: int = 0
):

    hourly_wage = get_hourly_wage(
        user_id
    )

    history = get_work_history(
        user_id,
        limit,
        offset
    )

    earnings_history = []

    for session in history["sessions"]:

        earnings = build_earnings_summary(
            session["working_seconds"],
            hourly_wage
        )

        earnings_history.append({
            **session,
            **earnings
        })

    return {

        "currency": "EUR",

        "is_estimate": True,

        "total_count": history["total_count"],

        "limit": history["limit"],

        "offset": history["offset"],

        "has_more": history["has_more"],

        "sessions": earnings_history
    }