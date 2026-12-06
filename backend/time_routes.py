import sqlite3

from datetime import date

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from backend.database import get_connection

from backend.permissions import get_permissions

from backend.time_tracking import (
    clock_in,
    clock_out,
    start_break,
    end_break,
    get_work_status
)

from backend.time_calculations import get_session_duration

from backend.time_overview import (
    get_daily_overview,
    get_monthly_overview
)

from backend.time_history import get_work_history


def execute_action(action, user_id):

    try:
        return action(user_id)

    except ValueError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except sqlite3.IntegrityError:

        raise HTTPException(
            status_code=409,
            detail="Work record conflict. Please try again."
        )


def check_employee_access(current_user, employee_id):

    if current_user["id"] == employee_id:
        return

    permissions = get_permissions(
        current_user["role"]
    )

    if "view_company_work_hours" in permissions:
        return

    if "view_team_work_hours" in permissions:

        connection = get_connection()

        try:
            employee = connection.execute(
                """
                SELECT employee_id
                FROM organization
                WHERE employee_id = ?
                  AND manager_id = ?
                """,
                (employee_id, current_user["id"])
            ).fetchone()

            if employee is not None:
                return

        finally:
            connection.close()

    raise HTTPException(
        status_code=403,
        detail="You cannot access this employee's work records."
    )


def create_time_router(require_permission):

    router = APIRouter(
        prefix="/time",
        tags=["Time Tracking"]
    )

    manage_own = require_permission(
        "manage_own_work_hours"
    )

    view_own = require_permission(
        "view_own_work_hours"
    )


    @router.post("/clock-in", status_code=201)
    def clock_in_route(
        current_user: dict = Depends(manage_own)
    ):

        return execute_action(
            clock_in,
            current_user["id"]
        )


    @router.post("/clock-out")
    def clock_out_route(
        current_user: dict = Depends(manage_own)
    ):

        return execute_action(
            clock_out,
            current_user["id"]
        )


    @router.post("/break/start", status_code=201)
    def start_break_route(
        current_user: dict = Depends(manage_own)
    ):

        return execute_action(
            start_break,
            current_user["id"]
        )


    @router.post("/break/end")
    def end_break_route(
        current_user: dict = Depends(manage_own)
    ):

        return execute_action(
            end_break,
            current_user["id"]
        )


    @router.get("/status")
    def work_status_route(
        current_user: dict = Depends(view_own)
    ):

        return get_work_status(
            current_user["id"]
        )


    @router.get("/daily")
    def daily_overview_route(
        selected_date: date | None = None,
        current_user: dict = Depends(view_own)
    ):

        if selected_date is not None:

            if not 1900 <= selected_date.year <= 9998:

                raise HTTPException(
                    status_code=422,
                    detail="Invalid date."
                )

        return get_daily_overview(
            current_user["id"],
            selected_date
        )


    @router.get("/monthly")
    def monthly_overview_route(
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

        return get_monthly_overview(
            current_user["id"],
            year,
            month
        )


    @router.get("/history")
    def work_history_route(
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        current_user: dict = Depends(view_own)
    ):

        return get_work_history(
            current_user["id"],
            limit,
            offset
        )


    @router.get("/sessions/{session_id}")
    def session_duration_route(
        session_id: int,
        current_user: dict = Depends(view_own)
    ):

        try:
            return get_session_duration(
                current_user["id"],
                session_id
            )

        except LookupError as error:

            raise HTTPException(
                status_code=404,
                detail=str(error)
            )


    @router.get("/employees/{employee_id}/history")
    def employee_history_route(
        employee_id: int,
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        current_user: dict = Depends(view_own)
    ):

        check_employee_access(
            current_user,
            employee_id
        )

        connection = get_connection()

        try:
            employee = connection.execute(
                "SELECT id FROM users WHERE id = ?",
                (employee_id,)
            ).fetchone()

            if employee is None:

                raise HTTPException(
                    status_code=404,
                    detail="Employee not found."
                )

        finally:
            connection.close()

        return get_work_history(
            employee_id,
            limit,
            offset
        )


    return router
