import pytest

from backend import database, documents

from test_documents import (
    client,
    login_as,
    upload_pdf,
    get_first_document
)


@pytest.mark.parametrize(
    "username",
    [
        "alexander",
        "zeynep",
        "priya",
        "omar",
        "minjun",
        "aiko",
        "sofia",
        "lucas"
    ]
)
def test_all_employees_access_own_documents(
    client,
    username
):

    headers = login_as(client, username)

    response = client.get(
        "/documents?scope=personal",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 3

    for document in response.json()["documents"]:

        download = client.get(
            f"/documents/{document['id']}/download",
            headers=headers
        )

        assert download.status_code == 200

        assert download.content.startswith(b"%PDF-")


@pytest.mark.parametrize(
    "username",
    [
        "alexander",
        "zeynep",
        "priya",
        "omar",
        "minjun",
        "aiko",
        "sofia",
        "lucas"
    ]
)
def test_all_employees_access_company_documents(
    client,
    username
):

    headers = login_as(client, username)

    response = client.get(
        "/documents?scope=company",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 5

    for document in response.json()["documents"]:

        assert document["scope"] == "company"

        download = client.get(
            f"/documents/{document['id']}/download",
            headers=headers
        )

        assert download.status_code == 200


def test_all_private_documents_are_isolated(client):

    usernames = [
        "alexander",
        "zeynep",
        "priya",
        "omar",
        "minjun",
        "aiko",
        "sofia",
        "lucas"
    ]

    employee_documents = {}

    for username in usernames:

        headers = login_as(client, username)

        response = client.get(
            "/documents?scope=personal",
            headers=headers
        )

        assert response.status_code == 200

        employee_documents[username] = {
            document["id"]
            for document in response.json()["documents"]
        }

        assert len(
            employee_documents[username]
        ) == 3

    for username in usernames:

        for other_username in usernames:

            if username == other_username:

                continue

            assert employee_documents[
                username
            ].isdisjoint(
                employee_documents[other_username]
            )


def test_user_id_query_manipulation(client):

    aiko = login_as(client, "aiko")

    lucas = login_as(client, "lucas")

    original = client.get(
        "/documents?scope=personal",
        headers=aiko
    ).json()

    lucas_documents = client.get(
        "/documents?scope=personal",
        headers=lucas
    ).json()

    manipulated = client.get(
        "/documents",
        headers=aiko,
        params={
            "scope": "personal",
            "user_id": 8,
            "owner_id": 8
        }
    )

    assert manipulated.status_code == 200

    assert manipulated.json() == original

    assert manipulated.json() != lucas_documents


def test_download_owner_manipulation(client):

    aiko = login_as(client, "aiko")

    lucas = login_as(client, "lucas")

    document = get_first_document(
        client,
        lucas,
        "personal"
    )

    response = client.get(
        f"/documents/{document['id']}/download",
        headers=aiko,
        params={
            "user_id": 8,
            "owner_id": 8
        }
    )

    assert response.status_code == 404


def test_private_document_existence_is_hidden(client):

    aiko = login_as(client, "aiko")

    lucas = login_as(client, "lucas")

    document = get_first_document(
        client,
        lucas,
        "personal"
    )

    forbidden = client.get(
        f"/documents/{document['id']}/download",
        headers=aiko
    )

    nonexistent = client.get(
        "/documents/999999/download",
        headers=aiko
    )

    assert forbidden.status_code == 404

    assert nonexistent.status_code == 404

    assert forbidden.json() == nonexistent.json()


def test_hr_cannot_download_uploaded_private_document(
    client
):

    hr = login_as(client, "priya")

    response = upload_pdf(
        client,
        hr,
        owner_id=6,
        title="Confidential Employee Document"
    )

    assert response.status_code == 201

    document_id = response.json()["id"]

    download = client.get(
        f"/documents/{document_id}/download",
        headers=hr
    )

    assert download.status_code == 404

    aiko = login_as(client, "aiko")

    authorized_download = client.get(
        f"/documents/{document_id}/download",
        headers=aiko
    )

    assert authorized_download.status_code == 200


def test_hr_cannot_search_other_private_documents(client):

    hr = login_as(client, "priya")

    response = upload_pdf(
        client,
        hr,
        owner_id=6,
        title="Unique Confidential Record"
    )

    assert response.status_code == 201

    search = client.get(
        "/documents",
        headers=hr,
        params={
            "search": "Unique Confidential Record"
        }
    )

    assert search.status_code == 200

    assert search.json()["total_count"] == 0


def test_revoked_hr_permission_blocks_upload(client):

    hr = login_as(client, "priya")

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

    response = upload_pdf(
        client,
        hr
    )

    assert response.status_code == 403


def test_unauthenticated_upload_creates_no_files(client):

    storage_path = documents.DOCUMENT_STORAGE_PATH

    files_before = {
        file.name
        for file in storage_path.iterdir()
    }

    response = client.post(
        "/documents/upload",
        data={
            "title": "Unauthorized Document",
            "description": "Security test",
            "category_id": 1,
            "scope": "personal",
            "owner_id": 6
        },
        files={
            "file": (
                "unauthorized.pdf",
                b"%PDF-1.4",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 401

    files_after = {
        file.name
        for file in storage_path.iterdir()
    }

    assert files_after == files_before


def test_invalid_token_cannot_access_documents(client):

    response = client.get(
        "/documents",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401


def test_private_download_security_headers(client):

    headers = login_as(client, "aiko")

    document = get_first_document(
        client,
        headers,
        "personal"
    )

    response = client.get(
        f"/documents/{document['id']}/download",
        headers=headers
    )

    assert response.status_code == 200

    assert response.headers[
        "cache-control"
    ] == "private, no-store"

    assert response.headers[
        "x-content-type-options"
    ] == "nosniff"

    assert response.headers[
        "x-frame-options"
    ] == "DENY"

    assert "attachment" in response.headers[
        "content-disposition"
    ]