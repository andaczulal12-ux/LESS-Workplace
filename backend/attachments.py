from backend.storage_quota import write_with_quota
from backend.demo_context import workspace_storage, get_workspace
from backend.storage_config import STORAGE_ROOT
from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile

from fastapi import UploadFile
from starlette.concurrency import run_in_threadpool

from backend.database import get_connection
from backend.file_validation import validate_file_content


STORAGE_PATH = STORAGE_ROOT / "attachments"


def get_attachment_storage():
    return workspace_storage(STORAGE_ROOT) / "attachments" if get_workspace() is not None else STORAGE_PATH

MAX_FILE_SIZE = 10 * 1024 * 1024

CHUNK_SIZE = 64 * 1024

CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg"
}

ALLOWED_EXTENSIONS = set(CONTENT_TYPES)


def init_attachments():

    get_attachment_storage().mkdir(
        parents=True,
        exist_ok=True
    )

    connection = get_connection()

    try:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                message_id INTEGER NOT NULL,

                original_filename TEXT NOT NULL,

                stored_filename TEXT NOT NULL UNIQUE,

                content_type TEXT NOT NULL,

                file_size INTEGER NOT NULL
                    CHECK (file_size > 0),

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (message_id)
                    REFERENCES messages(id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS
                idx_attachments_message
            ON attachments(message_id);
        """)

        connection.commit()

    finally:
        connection.close()


def validate_filename(filename: str):

    if not filename:
        raise ValueError("Filename is missing.")

    filename = filename.replace("\\", "/")
    filename = filename.split("/")[-1].strip()

    if not filename or len(filename) > 255:
        raise ValueError("Invalid filename.")

    if any(ord(character) < 32 for character in filename):
        raise ValueError("Invalid filename.")

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("File type is not allowed.")

    return filename, extension


def save_uploaded_file(file: UploadFile):

    file_path = None
    created = False

    try:
        original_filename, extension = validate_filename(
            file.filename or ""
        )

        stored_filename = uuid4().hex + extension

        get_attachment_storage().mkdir(
            parents=True,
            exist_ok=True
        )

        file_path = get_attachment_storage() / stored_filename

        file_size = 0

        with file_path.open("xb") as destination:

            created = True

            while True:

                chunk = file.file.read(CHUNK_SIZE)

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise ValueError(
                        "File exceeds the 10 MB limit."
                    )

                write_with_quota(destination, chunk)

        if file_size == 0:
            raise ValueError("File cannot be empty.")

        try:
            validate_file_content(
                file_path,
                extension
            )

        except BadZipFile as error:
            raise ValueError(
                "Invalid Office document."
            ) from error

        return {
            "original_filename": original_filename,
            "stored_filename": stored_filename,
            "content_type": CONTENT_TYPES[extension],
            "file_size": file_size
        }

    except BaseException:

        if created and file_path is not None:
            file_path.unlink(missing_ok=True)

        raise


def create_attachment_message(
    sender_id: int,
    receiver_id: int,
    content: str,
    file: UploadFile
):

    connection = None
    uploaded_file = None

    try:
        content = content.strip()

        if sender_id == receiver_id:
            raise ValueError(
                "You cannot message yourself."
            )

        if len(content) > 5000:
            raise ValueError(
                "Message is too long."
            )

        connection = get_connection()

        receiver = connection.execute(
            "SELECT id FROM users WHERE id = ?",
            (receiver_id,)
        ).fetchone()

        if receiver is None:
            raise LookupError("Receiver not found.")

        uploaded_file = save_uploaded_file(file)

        if not content:
            content = uploaded_file["original_filename"]

        message_cursor = connection.execute(
            """
            INSERT INTO messages (
                sender_id,
                receiver_id,
                content
            )
            VALUES (?, ?, ?)
            """,
            (sender_id, receiver_id, content)
        )

        message_id = message_cursor.lastrowid

        attachment_cursor = connection.execute(
            """
            INSERT INTO attachments (
                message_id,
                original_filename,
                stored_filename,
                content_type,
                file_size
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                message_id,
                uploaded_file["original_filename"],
                uploaded_file["stored_filename"],
                uploaded_file["content_type"],
                uploaded_file["file_size"]
            )
        )

        attachment_id = attachment_cursor.lastrowid

        message = connection.execute(
            "SELECT * FROM messages WHERE id = ?",
            (message_id,)
        ).fetchone()

        attachment = connection.execute(
            """
            SELECT
                id,
                message_id,
                original_filename,
                content_type,
                file_size,
                created_at
            FROM attachments
            WHERE id = ?
            """,
            (attachment_id,)
        ).fetchone()

        result = dict(message)

        result["attachments"] = [
            dict(attachment)
        ]

        connection.commit()

        return result

    except BaseException:

        try:
            if connection is not None:
                connection.rollback()

        finally:
            if uploaded_file is not None:

                file_path = (
                    get_attachment_storage()
                    / uploaded_file["stored_filename"]
                )

                file_path.unlink(missing_ok=True)

        raise

    finally:
        if connection is not None:
            connection.close()


async def send_message_with_attachment(
    sender_id: int,
    receiver_id: int,
    content: str,
    file: UploadFile
):

    return await run_in_threadpool(
        create_attachment_message,
        sender_id,
        receiver_id,
        content,
        file
    )


def get_attachment_for_download(
    attachment_id: int,
    user_id: int
):

    connection = get_connection()

    try:
        attachment = connection.execute(
            """
            SELECT
                attachments.id,
                attachments.original_filename,
                attachments.stored_filename,
                attachments.content_type,
                attachments.file_size

            FROM attachments

            JOIN messages
                ON attachments.message_id = messages.id

            WHERE attachments.id = ?

              AND (
                  messages.sender_id = ?
                  OR messages.receiver_id = ?
              )
            """,
            (attachment_id, user_id, user_id)
        ).fetchone()

        if attachment is None:
            raise LookupError("Attachment not found.")

        storage_root = get_attachment_storage().resolve()

        file_path = (
            storage_root
            / attachment["stored_filename"]
        ).resolve()

        if file_path.parent != storage_root:
            raise LookupError("Attachment not found.")

        if not file_path.is_file():
            raise LookupError("Attachment not found.")

        return {
            "file_path": file_path,
            "original_filename": attachment["original_filename"],
            "content_type": attachment["content_type"],
            "file_size": attachment["file_size"]
        }

    finally:
        connection.close()
