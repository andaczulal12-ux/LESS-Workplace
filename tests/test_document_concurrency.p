from concurrent.futures import ThreadPoolExecutor

from threading import Barrier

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

    return {
        file.name
        for file in documents.DOCUMENT_STORAGE_PATH.iterdir()
        if file.is_file()
    }


def test_concurrent_document_uploads(client):

    headers = login_as(client, "priya")

    count_before = get_document_count()

    files_before = get_stored_files()

    barrier = Barrier(5, timeout=15)

    def upload(index):

        barrier.wait()

        return upload_pdf(
            client,
            headers,
            title=f"Concurrent Document {index}",
            filename=f"document_{index}.pdf"
        )

    with ThreadPoolExecutor(max_workers=5) as executor:

        responses = list(
            executor.map(upload, range(5))
        )

    assert all(
        response.status_code == 201
        for response in responses
    )

    document_ids = {
        response.json()["id"]
        for response in responses
    }

    assert len(document_ids) == 5

    assert get_document_count() == count_before + 5

    files_after = get_stored_files()

    assert len(files_after - files_before) == 5

    assert files_before.issubset(files_after)


def test_same_filename_concurrent_uploads(client):

    headers = login_as(client, "priya")

    files_before = get_stored_files()

    barrier = Barrier(3, timeout=15)

    def upload(index):

        barrier.wait()

        return upload_pdf(
            client,
            headers,
            title=f"Shared Filename {index}",
            filename="contract.pdf"
        )

    with ThreadPoolExecutor(max_workers=3) as executor:

        responses = list(
            executor.map(upload, range(3))
        )

    assert all(
        response.status_code == 201
        for response in responses
    )

    files_after = get_stored_files()

    assert len(files_after - files_before) == 3

    assert files_before.issubset(files_after)

    aiko = login_as(client, "aiko")

    for response in responses:

        document_id = response.json()["id"]

        download = client.get(
            f"/documents/{document_id}/download",
            headers=aiko
        )

        assert download.status_code == 200


def test_permission_revoked_during_upload(
    client,
    monkeypatch
):

    headers = login_as(client, "priya")

    count_before = get_document_count()

    files_before = get_stored_files()

    original_save = document_upload.save_document_file

    def save_and_revoke_permission(file):

        saved_file = original_save(file)

        connection = database.get_connection()

        try:

            connection.execute(
                """
                UPDATE users

                SET role_id = (
                    SELECT id
                    FROM roles
                    WHERE name = 'Employee'
                )

                WHERE email = ?
                """,
                ("priya@less.example",)
            )

            connection.commit()

        finally:

            connection.close()

        return saved_file

    monkeypatch.setattr(
        document_upload,
        "save_document_file",
        save_and_revoke_permission
    )

    response = upload_pdf(
        client,
        headers
    )

    assert response.status_code == 403

    assert get_document_count() == count_before

    assert get_stored_files() == files_before