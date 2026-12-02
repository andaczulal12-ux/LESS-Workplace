import sqlite3

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    UploadFile,
    File,
    Form
)

from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from backend.messages import (
    send_message,
    get_conversation,
    get_conversations,
    mark_messages_as_read,
    get_unread_count,
    validate_message_content
)

from backend.attachments import (
    send_message_with_attachment,
    get_attachment_for_download
)

from backend.database import get_connection


class MessageRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    receiver_id: int = Field(gt=0)

    content: str = Field(
        min_length=1,
        max_length=5000
    )


class ReadRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    up_to_id: int = Field(gt=0)


def include_attachments(messages):

    if not messages:
        return messages

    message_ids = [
        message["id"]
        for message in messages
    ]

    placeholders = ",".join(
        "?" for _ in message_ids
    )

    connection = get_connection()

    try:
        attachments = connection.execute(
            f"""
            SELECT
                id,
                message_id,
                original_filename,
                content_type,
                file_size,
                created_at
            FROM attachments
            WHERE message_id IN ({placeholders})
            ORDER BY id
            """,
            message_ids
        ).fetchall()

        attachment_map = {}

        for attachment in attachments:

            message_id = attachment["message_id"]

            attachment_map.setdefault(
                message_id, []
            ).append(dict(attachment))

        for message in messages:

            message["attachments"] = attachment_map.get(
                message["id"], []
            )

        return messages

    finally:
        connection.close()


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
            message = send_message(
                sender_id=current_user["id"],
                receiver_id=data.receiver_id,
                content=data.content
            )

            message["attachments"] = []

            return message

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

        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=409,
                detail="Message could not be saved."
            )

    @router.post("/send-file", status_code=201)
    async def create_file_message(
        receiver_id: int = Form(..., gt=0),
        content: str = Form(default="", max_length=5000),
        file: UploadFile = File(...),
        current_user: dict = Depends(messaging_permission)
    ):

        try:
            if content.strip():
                content = validate_message_content(content)

            return await send_message_with_attachment(
                sender_id=current_user["id"],
                receiver_id=receiver_id,
                content=content,
                file=file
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

        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=409,
                detail="Attachment could not be saved."
            )

    @router.get("/attachments/{attachment_id}/download")
    def download_attachment(
        attachment_id: int,
        current_user: dict = Depends(messaging_permission)
    ):

        try:
            attachment = get_attachment_for_download(
                attachment_id=attachment_id,
                user_id=current_user["id"]
            )

            return FileResponse(
                path=attachment["file_path"],
                filename=attachment["original_filename"],
                media_type=attachment["content_type"],
                content_disposition_type="attachment",
                headers={
                    "X-Content-Type-Options": "nosniff",
                    "Cache-Control": "private, no-store"
                }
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
            messages = get_conversation(
                user_id=current_user["id"],
                other_user_id=employee_id,
                limit=limit,
                before_id=before_id
            )

            return include_attachments(messages)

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

        except LookupError as error:
            raise HTTPException(
                status_code=404,
                detail=str(error)
            )

    return router