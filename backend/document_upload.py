from pathlib import Path
from uuid import uuid4

from starlette.concurrency import run_in_threadpool

from backend.database import get_connection

from backend import documents

from backend.file_validation import validate_file_content


CHUNK_SIZE = 64 * 1024


def validate_document_filename(filename: str):

    if not filename:

        raise ValueError(
            "Filename is required."
        )

    filename = filename.replace("\\", "/")

    filename = filename.split("/")[-1].strip()

    if not filename or len(filename) > 255:

        raise ValueError(
            "Invalid filename."
        )

    if any(ord(character) < 32 for character in filename):

        raise ValueError(
            "Invalid filename."
        )

    extension = Path(filename).suffix.lower()

    if extension != ".pdf":

        raise ValueError(
            "Only PDF documents are allowed."
        )

    return filename


def save_document_file(file):

    original_filename = validate_document_filename(
        file.filename
    )

    storage_path = documents.DOCUMENT_STORAGE_PATH

    storage_path.mkdir(
        parents=True,
        exist_ok=True
    )

    stored_filename = f"{uuid4().hex}.pdf"

    file_path = storage_path / stored_filename

    file_size = 0

    created = False

    try:

        file.file.seek(0)

        with file_path.open("xb") as destination:

            created = True

            while True:

                chunk = file.file.read(
                    CHUNK_SIZE
                )

                if not chunk:

                    break

                file_size += len(chunk)

                if file_size > documents.MAX_DOCUMENT_SIZE:

                    raise ValueError(
                        "Document exceeds the 10 MB limit."
                    )

                destination.write(chunk)

        if file_size == 0:

            raise ValueError(
                "Document is empty."
            )

        validate_file_content(
            file_path,
            ".pdf"
        )

        return {

            "original_filename": original_filename,

            "stored_filename": stored_filename,

            "file_path": file_path,

            "file_size": file_size,

            "content_type": "application/pdf"
        }

    except Exception:

        if created:

            file_path.unlink(
                missing_ok=True
            )

        raise


def create_document(
    uploaded_by: int,
    title: str,
    description: str,
    category_id: int,
    scope: str,
    owner_id: int | None,
    file
):

    title = title.strip()

    description = description.strip()

    if not 1 <= len(title) <= 200:

        raise ValueError(
            "Document title must contain 1 to 200 characters."
        )

    if len(description) > 2000:

        raise ValueError(
            "Description is too long."
        )

    if "\x00" in title or "\x00" in description:

        raise ValueError(
            "Invalid document metadata."
        )

    if scope not in ("personal", "company"):

        raise ValueError(
            "Invalid document scope."
        )

    if scope == "personal" and owner_id is None:

        raise ValueError(
            "Personal documents require an owner."
        )

    if scope == "company" and owner_id is not None:

        raise ValueError(
            "Company documents cannot have a personal owner."
        )

    connection = get_connection()

    saved_file = None

    try:

        uploader = connection.execute(
            """
            SELECT users.id, roles.name AS role
            FROM users

            JOIN roles
                ON users.role_id = roles.id

            WHERE users.id = ?
            """,
            (uploaded_by,)
        ).fetchone()

        if uploader is None:

            raise LookupError(
                "Uploader not found."
            )

        if uploader["role"] != "HR Manager":

            raise PermissionError(
                "Only HR Managers can upload documents."
            )

        category = connection.execute(
            """
            SELECT id, scope
            FROM document_categories
            WHERE id = ?
            """,
            (category_id,)
        ).fetchone()

        if category is None:

            raise LookupError(
                "Document category not found."
            )

        if category["scope"] != scope:

            raise ValueError(
                "Category does not match document scope."
            )

        if owner_id is not None:

            owner = connection.execute(
                """
                SELECT id
                FROM users
                WHERE id = ?
                """,
                (owner_id,)
            ).fetchone()

            if owner is None:

                raise LookupError(
                    "Document owner not found."
                )

        saved_file = save_document_file(file)

        connection.execute("BEGIN IMMEDIATE")

        cursor = connection.execute(
            """
            INSERT INTO documents (

                title,
                description,
                category_id,
                scope,
                owner_id,
                uploaded_by,
                original_filename,
                stored_filename,
                content_type,
                file_size

            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                description,
                category_id,
                scope,
                owner_id,
                uploaded_by,
                saved_file["original_filename"],
                saved_file["stored_filename"],
                saved_file["content_type"],
                saved_file["file_size"]
            )
        )

        document = connection.execute(
            """
            SELECT

                id,
                title,
                description,
                category_id,
                scope,
                owner_id,
                uploaded_by,
                original_filename,
                content_type,
                file_size,
                created_at

            FROM documents

            WHERE id = ?
            """,
            (cursor.lastrowid,)
        ).fetchone()

        result = dict(document)

        connection.commit()

        return result

    except Exception:

        connection.rollback()

        if saved_file is not None:

            saved_file["file_path"].unlink(
                missing_ok=True
            )

        raise

    finally:

        connection.close()


async def upload_document(
    uploaded_by: int,
    title: str,
    description: str,
    category_id: int,
    scope: str,
    owner_id: int | None,
    file
):

    return await run_in_threadpool(
        create_document,
        uploaded_by,
        title,
        description,
        category_id,
        scope,
        owner_id,
        file
    )