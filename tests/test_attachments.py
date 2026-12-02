import secrets

import pytest
from fastapi.testclient import TestClient

from backend import database, security, attachments
from backend.main import app
from backend.seed import seed_database


TEST_PASSWORD = secrets.token_urlsafe(24)
TEST_SECRET = secrets.token_hex(32)

FILE_CONTENT = b"LESS project report"


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test_attachments.db"
    )

    monkeypatch.setattr(
        attachments,
        "STORAGE_PATH",
        tmp_path / "attachments"
    )

    monkeypatch.setattr(
        security,
        "SECRET_KEY",
        TEST_SECRET
    )

    monkeypatch.setenv(
        "DEMO_USER_PASSWORD",
        TEST_PASSWORD
    )

    seed_database()

    with TestClient(app) as test_client:
        yield test_client


def login_as(client, username):

    response = client.post(
        "/auth/login",
        json={
            "email": username + "@less.example",
            "password": TEST_PASSWORD
        }
    )

    assert response.status_code == 200

    return {
        "Authorization":
            f"Bearer {response.json()['access_token']}"
    }


def upload(
    client,
    headers,
    receiver_id=6,
    filename="report.txt",
    file_content=FILE_CONTENT,
    content="Project report"
):

    return client.post(
        "/messages/send-file",
        headers=headers,
        data={
            "receiver_id": receiver_id,
            "content": content
        },
        files={
            "file": (
                filename,
                file_content,
                "application/octet-stream"
            )
        }
    )


def test_successful_upload(client):

    headers = login_as(client, "zeynep")

    response = upload(client, headers)

    assert response.status_code == 201

    message = response.json()

    assert message["sender_id"] == 2
    assert message["receiver_id"] == 6
    assert len(message["attachments"]) == 1

    attachment = message["attachments"][0]

    assert attachment["original_filename"] == "report.txt"
    assert attachment["file_size"] == len(FILE_CONTENT)
    assert "stored_filename" not in attachment


def test_file_without_message(client):

    headers = login_as(client, "zeynep")

    response = upload(
        client,
        headers,
        content=""
    )

    assert response.status_code == 201
    assert response.json()["content"] == "report.txt"


def test_attachment_in_conversation(client):

    zeynep = login_as(client, "zeynep")
    aiko = login_as(client, "aiko")

    assert upload(client, zeynep).status_code == 201

    response = client.get(
        "/messages/conversation/2",
        headers=aiko
    )

    assert response.status_code == 200

    messages = response.json()

    assert len(messages) == 1
    assert len(messages[0]["attachments"]) == 1


@pytest.mark.parametrize(
    "username",
    ["zeynep", "aiko"]
)
def test_authorized_download(client, username):

    zeynep = login_as(client, "zeynep")

    response = upload(client, zeynep)

    assert response.status_code == 201

    attachment_id = response.json()["attachments"][0]["id"]

    headers = login_as(client, username)

    response = client.get(
        f"/messages/attachments/{attachment_id}/download",
        headers=headers
    )

    assert response.status_code == 200
    assert response.content == FILE_CONTENT
    assert "attachment" in response.headers["content-disposition"]
    assert response.headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize(
    "username",
    ["alexander", "minjun", "lucas"]
)
def test_unauthorized_download(client, username):

    zeynep = login_as(client, "zeynep")

    response = upload(client, zeynep)

    assert response.status_code == 201

    attachment_id = response.json()["attachments"][0]["id"]

    outsider = login_as(client, username)

    response = client.get(
        f"/messages/attachments/{attachment_id}/download",
        headers=outsider
    )

    assert response.status_code == 404


def test_upload_without_login(client):

    response = upload(client, {})

    assert response.status_code == 401


def test_download_without_login(client):

    response = client.get(
        "/messages/attachments/1/download"
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "filename",
    ["program.exe", "script.js", "malware.bat"]
)
def test_forbidden_file_types(client, filename):

    headers = login_as(client, "zeynep")

    response = upload(
        client,
        headers,
        filename=filename
    )

    assert response.status_code == 400
    assert list(attachments.STORAGE_PATH.iterdir()) == []


def test_empty_file(client):

    headers = login_as(client, "zeynep")

    response = upload(
        client,
        headers,
        file_content=b""
    )

    assert response.status_code == 400
    assert list(attachments.STORAGE_PATH.iterdir()) == []


def test_file_size_limit(client, monkeypatch):

    monkeypatch.setattr(
        attachments,
        "MAX_FILE_SIZE",
        1024
    )

    headers = login_as(client, "zeynep")

    response = upload(
        client,
        headers,
        file_content=b"a" * 1025
    )

    assert response.status_code == 400
    assert list(attachments.STORAGE_PATH.iterdir()) == []


def test_duplicate_filenames(client):

    headers = login_as(client, "zeynep")

    first = upload(
        client,
        headers,
        file_content=b"First document"
    )

    second = upload(
        client,
        headers,
        file_content=b"Second document"
    )

    assert first.status_code == 201
    assert second.status_code == 201

    files = list(attachments.STORAGE_PATH.iterdir())

    assert len(files) == 2
    assert files[0].name != files[1].name

    assert {file.read_bytes() for file in files} == {
        b"First document",
        b"Second document"
    }


def test_path_traversal_filename(client):

    headers = login_as(client, "zeynep")

    response = upload(
        client,
        headers,
        filename="../../report.txt"
    )

    assert response.status_code == 201

    attachment = response.json()["attachments"][0]

    assert attachment["original_filename"] == "report.txt"

    files = list(attachments.STORAGE_PATH.iterdir())

    assert len(files) == 1

    assert files[0].resolve().parent == (
        attachments.STORAGE_PATH.resolve()
    )


def test_nonexistent_receiver(client):

    headers = login_as(client, "zeynep")

    response = upload(
        client,
        headers,
        receiver_id=99999
    )

    assert response.status_code == 404
    assert list(attachments.STORAGE_PATH.iterdir()) == []


def test_file_to_self(client):

    headers = login_as(client, "zeynep")

    response = upload(
        client,
        headers,
        receiver_id=2
    )

    assert response.status_code == 400


def test_nonexistent_attachment(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/messages/attachments/99999/download",
        headers=headers
    )

    assert response.status_code == 404


def test_failed_upload_creates_no_message(client):

    headers = login_as(client, "zeynep")

    response = upload(
        client,
        headers,
        filename="program.exe"
    )

    assert response.status_code == 400

    response = client.get(
        "/messages/conversation/6",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json() == []