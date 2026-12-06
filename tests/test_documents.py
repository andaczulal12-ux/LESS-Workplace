import secrets

import pytest

from fastapi.testclient import TestClient

from backend import database, security
from backend import documents, attachments

from backend.main import app

from backend.seed import seed_database

from backend.seed_documents import (
    seed_documents,
    generate_pdf
)


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test_less.db"
    )

    monkeypatch.setattr(
        documents,
        "DOCUMENT_STORAGE_PATH",
        tmp_path / "documents"
    )

    monkeypatch.setattr(
        attachments,
        "STORAGE_PATH",
        tmp_path / "attachments"
    )

    monkeypatch.setattr(
        security,
        "SECRET_KEY",
        secrets.token_hex(32)
    )

    monkeypatch.setenv(
        "DEMO_USER_PASSWORD",
        "DocumentTest2026!"
    )

    seed_database()

    seed_documents()

    with TestClient(app) as test_client:

        yield test_client


def login_as(client, username="aiko"):

    response = client.post(
        "/auth/login",
        json={
            "email": f"{username}@less.example",
            "password": "DocumentTest2026!"
        }
    )

    assert response.status_code == 200

    return {
        "Authorization":
            f"Bearer {response.json()['access_token']}"
    }


def get_category_id(
    client,
    headers,
    name
):

    response = client.get(
        "/documents/categories",
        headers=headers
    )

    assert response.status_code == 200

    for category in response.json():

        if category["name"] == name:

            return category["id"]

    raise AssertionError(
        "Category not found."
    )


def get_first_document(
    client,
    headers,
    scope
):

    response = client.get(
        f"/documents?scope={scope}",
        headers=headers
    )

    assert response.status_code == 200

    return response.json()["documents"][0]


def upload_pdf(
    client,
    headers,
    scope="personal",
    owner_id=6,
    title="Test Document",
    category_name="Employment Contracts",
    filename="test.pdf",
    content=None
):

    category_id = get_category_id(
        client,
        headers,
        category_name
    )

    if content is None:

        with generate_pdf(
            title,
            "Test Employee",
            category_name
        ) as buffer:

            content = buffer.getvalue()

    data = {

        "title": title,

        "description": "Automated test document",

        "category_id": category_id,

        "scope": scope
    }

    if owner_id is not None:

        data["owner_id"] = owner_id

    return client.post(

        "/documents/upload",

        headers=headers,

        data=data,

        files={
            "file": (
                filename,
                content,
                "application/pdf"
            )
        }
    )


def test_document_categories(client):

    headers = login_as(client)

    response = client.get(
        "/documents/categories",
        headers=headers
    )

    assert response.status_code == 200

    assert len(response.json()) == 10


@pytest.mark.parametrize(
    "scope",
    ["personal", "company"]
)
def test_category_filter(client, scope):

    headers = login_as(client)

    response = client.get(
        f"/documents/categories?scope={scope}",
        headers=headers
    )

    assert response.status_code == 200

    categories = response.json()

    assert len(categories) == 5

    assert all(
        category["scope"] == scope
        for category in categories
    )


def test_all_accessible_documents(client):

    headers = login_as(client)

    response = client.get(
        "/documents",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 8


@pytest.mark.parametrize(
    "scope,expected",
    [
        ("personal", 3),
        ("company", 5)
    ]
)
def test_document_scope_filter(
    client,
    scope,
    expected
):

    headers = login_as(client)

    response = client.get(
        f"/documents?scope={scope}",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == expected


def test_document_search(client):

    headers = login_as(client)

    response = client.get(
        "/documents?search=employment",
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_count"] == 1

    assert (
        result["documents"][0]["title"]
        == "Employment Contract 2026"
    )


def test_search_no_results(client):

    headers = login_as(client)

    response = client.get(
        "/documents?search=nonexistent123",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 0


@pytest.mark.parametrize(
    "search,expected",
    [
        ("%", 0),
        ("_", 8),
        ("' OR 1=1 --", 0)
    ]
)
def test_safe_search(client, search, expected):

    headers = login_as(client)

    response = client.get(
        "/documents",
        headers=headers,
        params={"search": search}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == expected


def test_category_document_filter(client):

    headers = login_as(client)

    category_id = get_category_id(
        client,
        headers,
        "Payslips"
    )

    response = client.get(
        f"/documents?category_id={category_id}",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 1


def test_document_pagination(client):

    headers = login_as(client)

    first = client.get(
        "/documents?limit=3&offset=0",
        headers=headers
    ).json()

    second = client.get(
        "/documents?limit=3&offset=3",
        headers=headers
    ).json()

    assert first["total_count"] == 8

    assert len(first["documents"]) == 3

    assert first["has_more"] is True

    first_ids = {
        document["id"]
        for document in first["documents"]
    }

    second_ids = {
        document["id"]
        for document in second["documents"]
    }

    assert first_ids.isdisjoint(second_ids)


def test_personal_document_isolation(client):

    aiko = login_as(client, "aiko")

    lucas = login_as(client, "lucas")

    aiko_documents = client.get(
        "/documents?scope=personal",
        headers=aiko
    ).json()["documents"]

    lucas_documents = client.get(
        "/documents?scope=personal",
        headers=lucas
    ).json()["documents"]

    aiko_ids = {
        document["id"]
        for document in aiko_documents
    }

    lucas_ids = {
        document["id"]
        for document in lucas_documents
    }

    assert len(aiko_ids) == 3

    assert len(lucas_ids) == 3

    assert aiko_ids.isdisjoint(lucas_ids)


def test_company_documents_shared(client):

    aiko = login_as(client, "aiko")

    lucas = login_as(client, "lucas")

    aiko_documents = client.get(
        "/documents?scope=company",
        headers=aiko
    ).json()["documents"]

    lucas_documents = client.get(
        "/documents?scope=company",
        headers=lucas
    ).json()["documents"]

    assert aiko_documents == lucas_documents

    assert len(aiko_documents) == 5


def test_private_document_download(client):

    headers = login_as(client)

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

    assert response.content.startswith(b"%PDF-")

    assert response.headers["content-type"] == "application/pdf"

    assert "attachment" in response.headers["content-disposition"]

    assert response.headers["cache-control"] == "private, no-store"

    assert response.headers["x-content-type-options"] == "nosniff"


def test_company_document_download(client):

    headers = login_as(client)

    document = get_first_document(
        client,
        headers,
        "company"
    )

    response = client.get(
        f"/documents/{document['id']}/download",
        headers=headers
    )

    assert response.status_code == 200

    assert response.content.startswith(b"%PDF-")


@pytest.mark.parametrize(
    "username",
    [
        "lucas",
        "alexander",
        "zeynep",
        "priya",
        "minjun"
    ]
)
def test_other_employee_download_denied(
    client,
    username
):

    aiko = login_as(client, "aiko")

    other_user = login_as(client, username)

    document = get_first_document(
        client,
        aiko,
        "personal"
    )

    response = client.get(
        f"/documents/{document['id']}/download",
        headers=other_user
    )

    assert response.status_code == 404

    assert response.json()["detail"] == "Document not found."


def test_missing_document(client):

    headers = login_as(client)

    response = client.get(
        "/documents/999999/download",
        headers=headers
    )

    assert response.status_code == 404


def test_hr_personal_upload(client):

    hr = login_as(client, "priya")

    response = upload_pdf(
        client,
        hr
    )

    assert response.status_code == 201

    document = response.json()

    assert document["owner_id"] == 6

    assert document["scope"] == "personal"

    aiko = login_as(client, "aiko")

    result = client.get(
        "/documents?search=Test Document",
        headers=aiko
    ).json()

    assert result["total_count"] == 1

    download = client.get(
        f"/documents/{document['id']}/download",
        headers=aiko
    )

    assert download.status_code == 200


def test_hr_company_upload(client):

    hr = login_as(client, "priya")

    response = upload_pdf(

        client,

        hr,

        scope="company",

        owner_id=None,

        category_name="Company Policies"
    )

    assert response.status_code == 201

    lucas = login_as(client, "lucas")

    result = client.get(
        "/documents?scope=company",
        headers=lucas
    ).json()

    assert result["total_count"] == 6


@pytest.mark.parametrize(
    "username",
    [
        "aiko",
        "alexander",
        "zeynep",
        "minjun"
    ]
)
def test_unauthorized_upload(
    client,
    username
):

    headers = login_as(client, username)

    response = upload_pdf(
        client,
        headers
    )

    assert response.status_code == 403


def test_personal_document_requires_owner(client):

    hr = login_as(client, "priya")

    response = upload_pdf(
        client,
        hr,
        owner_id=None
    )

    assert response.status_code == 400


def test_company_document_cannot_have_owner(client):

    hr = login_as(client, "priya")

    response = upload_pdf(

        client,

        hr,

        scope="company",

        owner_id=6,

        category_name="Company Policies"
    )

    assert response.status_code == 400


def test_category_scope_mismatch(client):

    hr = login_as(client, "priya")

    response = upload_pdf(

        client,

        hr,

        category_name="Company Policies"
    )

    assert response.status_code == 400


def test_invalid_owner(client):

    hr = login_as(client, "priya")

    response = upload_pdf(
        client,
        hr,
        owner_id=999999
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "filename,content",
    [
        ("test.txt", b"Not a PDF"),
        ("test.pdf", b"Fake PDF content"),
        ("test.pdf", b"")
    ]
)
def test_invalid_document_upload(
    client,
    filename,
    content
):

    hr = login_as(client, "priya")

    response = upload_pdf(

        client,

        hr,

        filename=filename,

        content=content
    )

    assert response.status_code == 400


def test_document_size_limit(client):

    hr = login_as(client, "priya")

    content = (
        b"%PDF-1.4\n"
        + b"A" * documents.MAX_DOCUMENT_SIZE
    )

    response = upload_pdf(
        client,
        hr,
        content=content
    )

    assert response.status_code == 400


def test_storage_path_not_exposed(client):

    headers = login_as(client)

    response = client.get(
        "/documents",
        headers=headers
    )

    for document in response.json()["documents"]:

        assert "stored_filename" not in document

        assert "file_path" not in document


@pytest.mark.parametrize(
    "endpoint",
    [
        "/documents",
        "/documents/categories",
        "/documents/1/download"
    ]
)
def test_authentication_required(
    client,
    endpoint
):

    response = client.get(endpoint)

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    [
        "/documents?scope=invalid",
        "/documents?limit=0",
        "/documents?limit=101",
        "/documents?offset=-1",
        "/documents?category_id=0",
        "/documents/categories?scope=invalid"
    ]
)
def test_invalid_parameters(
    client,
    endpoint
):

    headers = login_as(client)

    response = client.get(
        endpoint,
        headers=headers
    )

    assert response.status_code == 422


def test_demo_seed_idempotency(client):

    seed_documents()

    connection = database.get_connection()

    try:

        count = connection.execute(
            "SELECT COUNT(*) FROM documents"
        ).fetchone()[0]

        assert count == 29

    finally:

        connection.close()