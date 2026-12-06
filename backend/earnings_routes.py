from datetime import date

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from backend.earnings import (
    get_hourly_wage,
    format_currency,
    get_daily_earnings,
    get_monthly_earnings
)

from backend.earnings_history import (
    get_earnings_history
)


def create_earnings_router(require_permission):

    router = APIRouter(
        prefix="/earnings",
        tags=["Earnings"]
    )

    view_own = require_permission(
        "view_own_earnings"
    )


    @router.get("/hourly-rate")
    def hourly_rate_route(
        current_user: dict = Depends(view_own)
    ):

        wage = get_hourly_wage(
            current_user["id"]
        )

        return {

            "currency": "EUR",

            "hourly_wage_cents": wage,

            "hourly_wage": format_currency(
                wage
            )
        }


    @router.get("/daily")
    def daily_earnings_route(
        selected_date: date | None = None,
        current_user: dict = Depends(view_own)
    ):

        if selected_date is not None:

            if not 1900 <= selected_date.year <= 9998:

                raise HTTPException(
                    status_code=422,
                    detail="Invalid date."
                )

        return get_daily_earnings(
            current_user["id"],
            selected_date
        )


    @router.get("/monthly")
    def monthly_earnings_route(
        year: int | None = Query(
            default=None,
            ge=1900,
            le=9998
        ),

        month: int | None = Query(
            default=None,
            ge=1,
            le=12
        ),

        current_user: dict = Depends(view_own)
    ):

        return get_monthly_earnings(
            current_user["id"],
            year,
            month
        )


    @router.get("/history")
    def earnings_history_route(
        limit: int = Query(
            default=50,
            ge=1,
            le=100
        ),

        offset: int = Query(
            default=0,
            ge=0
        ),

        current_user: dict = Depends(view_own)
    ):

        return get_earnings_history(
            current_user["id"],
            limit,
            offset
        )


    return router