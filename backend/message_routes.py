from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from backend.messages import (
    send_message,
    get_conversation,
    get_conversations,
    mark_messages_as_read,
    get_unread_count
)


class MessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    receiver_id: int = Field(gt=0)
    content: str = Field(min_length=1, max_length=5000)


class ReadRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    up_to_id: int = Field(gt=0)


def create_message_router(require_permission):

    router = APIRouter(
        prefix="/messages",
        tags=["Communication Center"]
    )

    messaging_permission = require_permission(
        "send_messages"
    )

    @router.post("/send", status_code=201)
    def create_message(
        data: MessageRequest,
        current_user: dict = Depends(messaging_permission)
    ):
        try:
            return send_message(
                sender_id=current_user["id"],
                receiver_id=data.receiver_id,
                content=data.content
            )

        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        except LookupError as error:
            raise HTTPException(
                status_code=404,
                detail=str(error)
            )

    @router.get("/conversations")
    def conversation_list(
        current_user: dict = Depends(messaging_permission)
    ):
        return get_conversations(
            current_user["id"]
        )

    @router.get("/unread")
    def unread_messages(
        current_user: dict = Depends(messaging_permission)
    ):
        return get_unread_count(
            current_user["id"]
        )

    @router.get("/conversation/{employee_id}")
    def conversation_history(
        employee_id: int,
        limit: int = Query(default=50, ge=1, le=100),
        before_id: int | None = Query(default=None, gt=0),
        current_user: dict = Depends(messaging_permission)
    ):
        try:
            return get_conversation(
                user_id=current_user["id"],
                other_user_id=employee_id,
                limit=limit,
                before_id=before_id
            )

        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        except LookupError as error:
            raise HTTPException(
                status_code=404,
                detail=str(error)
            )

    @router.post("/conversation/{employee_id}/read")
    def read_messages(
        employee_id: int,
        data: ReadRequest,
        current_user: dict = Depends(messaging_permission)
    ):
        try:
            return mark_messages_as_read(
                user_id=current_user["id"],
                other_user_id=employee_id,
                up_to_id=data.up_to_id
            )

        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

    return router