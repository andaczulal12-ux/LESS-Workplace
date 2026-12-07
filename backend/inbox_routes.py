from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Path
)

from pydantic import BaseModel, ConfigDict, Field

from backend.inbox_search import search_emails

from backend.inbox_details import (
    get_email_detail,
    mark_email_as_read,
    mark_email_as_unread
)

from backend.inbox_priority import (
    update_email_priority
)

from backend.inbox_assignment import (
    assign_email_department
)

from backend.inbox_statistics import (
    get_inbox_statistics
)


Priority = Literal[
    "unclassified",
    "low",
    "normal",
    "high",
    "urgent"
]


EmailStatus = Literal[
    "open",
    "in_progress",
    "resolved"
]


class PriorityRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    priority: Priority


class DepartmentRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    department_id: int | None = Field(gt=0)


def execute_inbox_action(function, *args, **kwargs):

    try:

        return function(*args, **kwargs)

    except PermissionError as error:

        raise HTTPException(
            status_code=403,
            detail=str(error)
        ) from error

    except LookupError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error


def create_inbox_router(require_permission):

    router = APIRouter(
        prefix="/inbox",
        tags=["Smart Inbox"]
    )

    view_inbox = require_permission(
        "view_department_emails"
    )

    manage_priority = require_permission(
        "manage_email_priority"
    )

    assign_department = require_permission(
        "assign_email_department"
    )


    @router.get("")
    def list_emails(

        search: str = Query(
            default="",
            max_length=200
        ),

        department_id: int | None = Query(
            default=None,
            gt=0
        ),

        priority: Priority | None = None,

        status: EmailStatus | None = None,

        unread_only: bool = False,

        unassigned_only: bool = False,

        limit: int = Query(
            default=50,
            ge=1,
            le=100
        ),

        offset: int = Query(
            default=0,
            ge=0
        ),

        current_user: dict = Depends(view_inbox)

    ):

        return execute_inbox_action(

            search_emails,

            user_id=current_user["id"],

            search=search,

            department_id=department_id,

            priority=priority,

            status=status,

            unread_only=unread_only,

            unassigned_only=unassigned_only,

            limit=limit,

            offset=offset

        )


    @router.get("/statistics")
    def inbox_statistics(

        current_user: dict = Depends(view_inbox)

    ):

        return execute_inbox_action(
            get_inbox_statistics,
            current_user["id"]
        )


    @router.get("/{email_id}")
    def email_detail(

        email_id: int = Path(gt=0),

        current_user: dict = Depends(view_inbox)

    ):

        return execute_inbox_action(
            get_email_detail,
            current_user["id"],
            email_id
        )


    @router.post("/{email_id}/read")
    def read_email(

        email_id: int = Path(gt=0),

        current_user: dict = Depends(view_inbox)

    ):

        return execute_inbox_action(
            mark_email_as_read,
            current_user["id"],
            email_id
        )


    @router.post("/{email_id}/unread")
    def unread_email(

        email_id: int = Path(gt=0),

        current_user: dict = Depends(view_inbox)

    ):

        return execute_inbox_action(
            mark_email_as_unread,
            current_user["id"],
            email_id
        )


    @router.patch("/{email_id}/priority")
    def change_priority(

        data: PriorityRequest,

        email_id: int = Path(gt=0),

        current_user: dict = Depends(manage_priority)

    ):

        return execute_inbox_action(
            update_email_priority,
            current_user["id"],
            email_id,
            data.priority
        )


    @router.patch("/{email_id}/department")
    def change_department(

        data: DepartmentRequest,

        email_id: int = Path(gt=0),

        current_user: dict = Depends(assign_department)

    ):

        return execute_inbox_action(
            assign_email_department,
            current_user["id"],
            email_id,
            data.department_id
        )


    return router