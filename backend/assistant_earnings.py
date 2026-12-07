from backend.permissions import check_permission

from backend.earnings import (
    get_daily_earnings,
    get_monthly_earnings
)


def get_personal_earnings(
    current_user: dict,
    period: str,
    year: int | None = None,
    month: int | None = None
) -> dict:

    check_permission(
        current_user,
        "view_own_earnings"
    )

    user_id = current_user["id"]

    if period == "today":

        earnings = get_daily_earnings(
            user_id=user_id
        )

    elif period == "this_month":

        earnings = get_monthly_earnings(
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

        earnings = get_monthly_earnings(
            user_id=user_id,
            year=year,
            month=month
        )

    else:

        raise ValueError(
            "Invalid earnings period."
        )

    return {
        "type": "earnings",
        "period": period,
        "year": year,
        "month": month,
        "data": earnings
    }