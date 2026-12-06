from pathlib import Path
from uuid import UUID

from backend.database import get_connection

from backend import documents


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

                OR

                (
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

            raise LookupError(
                "Document not found."
            )

        stored_filename = document["stored_filename"]

        try:

            filename = Path(stored_filename)

            if filename.suffix != ".pdf":

                raise ValueError()

            if UUID(filename.stem).hex != filename.stem:

                raise ValueError()

            if filename.name != stored_filename:

                raise ValueError()

        except (ValueError, AttributeError):

            raise LookupError(
                "Document file not found."
            )

        storage_path = (
            documents.DOCUMENT_STORAGE_PATH.resolve()
        )

        file_path = (
            storage_path / stored_filename
        ).resolve()

        if file_path.parent != storage_path:

            raise LookupError(
                "Document file not found."
            )

        if not file_path.is_file():

            raise LookupError(
                "Document file not found."
            )

        return {

            "id": document["id"],

            "title": document["title"],

            "original_filename":
                document["original_filename"],

            "content_type":
                document["content_type"],

            "file_size":
                document["file_size"],

            "file_path": file_path
        }

    finally:

        connection.close()