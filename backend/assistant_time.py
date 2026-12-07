from backend.permissions import check_permission

from backend.time_overview import (
    get_daily_overview,
    get_monthly_overview
)


def get_working_hours(
    current_user: dict,
    period: str,
    year: int | None = None,
    month: int | None = None
) -> dict:

    check_permission(
        current_user,
        "view_own_work_hours"
    )

    user_id = current_user["id"]

    if period == "today":

        overview = get_daily_overview(
            user_id=user_id
        )

    elif period == "this_month":

        overview = get_monthly_overview(
            user_id=user_id
        )

    elif period == "specific_month":

        if year is None or month is None:

            raise ValueError(
                "Year and month are required."
            )

        if not 1900 <= year <= 9998:

            raise ValueError(
                "Invalid year."
            )

        if not 1 <= month <= 12:

            raise ValueError(
                "Invalid month."
            )

        overview = get_monthly_overview(
            user_id=user_id,
            year=year,
            month=month
        )

    else:

        raise ValueError(
            "Invalid time period."
        )

    return {
        "type": "working_hours",
        "period": period,
        "data": overview
    }