import pytest

from backend import database, documents

from backend import document_upload

from test_documents import (
    client,
    login_as,
    upload_pdf
)


def get_document_count():

    connection = database.get_connection()

    try:

        return connection.execute(
            "SELECT COUNT(*) FROM documents"
        ).fetchone()[0]

    finally:

        connection.close()


def get_stored_files():

    storage_path = documents.DOCUMENT_STORAGE_PATH

    if not storage_path.exists():

        return set()

    return {
        file.name
        for file in storage_path.iterdir()
        if file.is_file()
    }


def install_failure_trigger():

    connection = database.get_connection()

    try:

        connection.execute(
            """
            CREATE TRIGGER reject_test_document

            BEFORE INSERT ON documents

            BEGIN

                SELECT RAISE(
                    ABORT,
                    'Simulated database failure'
                );

            END;
            """
        )

        connection.commit()

    finally:

        connection.close()


def test_database_failure_returns_conflict(client):

    headers = login_as(client, "priya")

    install_failure_trigger()

    response = upload_pdf(
        client,
        headers
    )

    assert response.status_code == 409


def test_database_failure_preserves_document_count(client):

    headers = login_as(client, "priya")

    count_before = get_document_count()

    install_failure_trigger()

    response = upload_pdf(
        client,
        headers
    )

    assert response.status_code == 409

    assert get_document_count() == count_before


def test_database_failure_removes_uploaded_file(client):

    headers = login_as(client, "priya")

    files_before = get_stored_files()

    install_failure_trigger()

    response = upload_pdf(
        client,
        headers
    )

    assert response.status_code == 409

    assert get_stored_files() == files_before


def test_successful_upload_creates_one_record(client):

    headers = login_as(client, "priya")

    count_before = get_document_count()

    response = upload_pdf(
        client,
        headers
    )

    assert response.status_code == 201

    assert get_document_count() == count_before + 1


def test_successful_upload_creates_one_file(client):

    headers = login_as(client, "priya")

    files_before = get_stored_files()

    response = upload_pdf(
        client,
        headers
    )

    assert response.status_code == 201

    files_after = get_stored_files()

    assert len(files_after - files_before) == 1

    assert files_before.issubset(files_after)


def test_failed_upload_does_not_damage_existing_files(client):

    headers = login_as(client, "priya")

    storage_path = documents.DOCUMENT_STORAGE_PATH

    original_files = {

        file.name: file.read_bytes()

        for file in storage_path.iterdir()

        if file.is_file()
    }

    install_failure_trigger()

    response = upload_pdf(
        client,
        headers
    )

    assert response.status_code == 409

    for filename, original_content in original_files.items():

        file_path = storage_path / filename

        assert file_path.exists()

        assert file_path.read_bytes() == original_content


def test_system_recovers_after_database_failure(client):

    headers = login_as(client, "priya")

    count_before = get_document_count()

    install_failure_trigger()

    failed_response = upload_pdf(
        client,
        headers
    )

    assert failed_response.status_code == 409

    connection = database.get_connection()

    try:

        connection.execute(
            "DROP TRIGGER reject_test_document"
        )

        connection.commit()

    finally:

        connection.close()

    successful_response = upload_pdf(
        client,
        headers
    )

    assert successful_response.status_code == 201

    assert get_document_count() == count_before + 1


def test_failure_after_insert_rolls_back_record(
    client,
    monkeypatch
):

    headers = login_as(client, "priya")

    count_before = get_document_count()

    files_before = get_stored_files()

    original_get_connection = document_upload.get_connection

    class FailingConnection:

        def __init__(self, connection):

            self.connection = connection

        def execute(self, *args, **kwargs):

            return self.connection.execute(
                *args,
                **kwargs
            )

        def commit(self):

            raise RuntimeError(
                "Simulated commit failure"
            )

        def rollback(self):

            return self.connection.rollback()

        def close(self):

            return self.connection.close()

    def get_failing_connection():

        return FailingConnection(
            original_get_connection()
        )

    monkeypatch.setattr(
        document_upload,
        "get_connection",
        get_failing_connection
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated commit failure"
    ):

        upload_pdf(
            client,
            headers
        )

    assert get_document_count() == count_before

    assert get_stored_files() == files_before