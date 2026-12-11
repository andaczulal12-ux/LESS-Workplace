from pathlib import Path
from uuid import UUID

from backend.database import get_connection

from backend import documents


def resolve_document_path(stored_filename: str):

    if not isinstance(stored_filename, str):

        raise LookupError("Document not found.")

    filename = Path(stored_filename)

    if filename.name != stored_filename:

        raise LookupError("Document not found.")

    if filename.suffix != ".pdf":

        raise LookupError("Document not found.")

    try:

        if UUID(filename.stem).hex != filename.stem:

            raise LookupError("Document not found.")

    except ValueError:

        raise LookupError("Document not found.")

    try:

        storage_path = (
            documents.get_document_storage().resolve()
        )

        candidate = storage_path / stored_filename

        if candidate.is_symlink():

            raise LookupError("Document not found.")

        file_path = candidate.resolve(strict=True)

        if file_path.parent != storage_path:

            raise LookupError("Document not found.")

        if not file_path.is_file():

            raise LookupError("Document not found.")

        if file_path.stat().st_nlink > 1:

            raise LookupError("Document not found.")

        return file_path

    except (OSError, RuntimeError):

        raise LookupError("Document not found.")


def get_document_for_download(
    user_id: int,
    document_id: int
):

    connection = get_connection()

    try:

        document = connection.execute(
            """
            SELECT

                id,
                title,
                original_filename,
                stored_filename,
                content_type,
                file_size,
                scope

            FROM documents

            WHERE id = ?

            AND (

                scope = 'company'

                OR (

                    scope = 'personal'

                    AND owner_id = ?

                )

            )
            """,
            (
                document_id,
                user_id
            )
        ).fetchone()

        if document is None:

            raise LookupError("Document not found.")

        file_path = resolve_document_path(
            document["stored_filename"]
        )

        try:

            actual_size = file_path.stat().st_size

            if actual_size != document["file_size"]:

                raise LookupError("Document not found.")

            if not 0 < actual_size <= documents.MAX_DOCUMENT_SIZE:

                raise LookupError("Document not found.")

            with file_path.open("rb") as file:

                if not file.read(5).startswith(b"%PDF-"):

                    raise LookupError("Document not found.")

        except OSError:

            raise LookupError("Document not found.")

        return {

            "id": document["id"],

            "title": document["title"],

            "original_filename": document["original_filename"],

            "content_type": document["content_type"],

            "file_size": document["file_size"],

            "file_path": file_path
        }

    finally:

        connection.close()
