import secrets
import io
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from backend import database, security, attachments
from backend.main import app
from backend.seed import seed_database


TEST_PASSWORD = secrets.token_urlsafe(24)
TEST_SECRET = secrets.token_hex(32)


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "security_test.db"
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


def login(client):

    response = client.post(
        "/auth/login",
        json={
            "email": "zeynep@less.example",
            "password": TEST_PASSWORD
        }
    )

    assert response.status_code == 200

    return {
        "Authorization":
            f"Bearer {response.json()['access_token']}"
    }


def upload(client, headers, filename, content):

    return client.post(
        "/messages/send-file",
        headers=headers,
        data={
            "receiver_id": 6,
            "content": "Security test"
        },
        files={
            "file": (
                filename,
                content,
                "application/octet-stream"
            )
        }
    )


@pytest.mark.parametrize(
    "filename",
    [
        "fake.pdf",
        "fake.png",
        "fake.jpg",
        "fake.jpeg",
        "fake.docx",
        "fake.xlsx",
        "fake.pptx"
    ]
)
def test_fake_file_content(client, filename):

    headers = login(client)

    response = upload(
        client,
        headers,
        filename,
        b"This is not a valid document."
    )

    assert response.status_code == 400
    assert list(attachments.STORAGE_PATH.iterdir()) == []


@pytest.mark.parametrize(
    "filename, content",
    [
        ("report.pdf", b"%PDF-1.7\n"),
        ("image.png", b"\x89PNG\r\n\x1a\n"),
        ("photo.jpg", b"\xff\xd8\xff"),
        ("notes.txt", b"LESS Workplace"),
        ("data.csv", b"name,department\nAiko,IT")
    ]
)
def test_valid_file_signature(
    client,
    filename,
    content
):

    headers = login(client)

    response = upload(
        client,
        headers,
        filename,
        content
    )

    assert response.status_code == 201


def test_invalid_text_encoding(client):

    headers = login(client)

    response = upload(
        client,
        headers,
        "invalid.txt",
        b"\xff\xfe\x00\x01"
    )

    assert response.status_code == 400
    assert list(attachments.STORAGE_PATH.iterdir()) == []


def test_fake_office_archive(client):

    headers = login(client)

    buffer = io.BytesIO()

    with ZipFile(buffer, "w") as archive:

        archive.writestr(
            "random.txt",
            "Not an Office document"
        )

    response = upload(
        client,
        headers,
        "fake.docx",
        buffer.getvalue()
    )

    assert response.status_code == 400


def test_nonexistent_read_employee(client):

    headers = login(client)

    response = client.post(
        "/messages/conversation/99999/read",
        headers=headers,
        json={"up_to_id": 1}
    )

    assert response.status_code == 404


def test_invalid_message_characters(client):

    headers = login(client)

    response = client.post(
        "/messages/send",
        headers=headers,
        json={
            "receiver_id": 6,
            "content": "Hello\x00World"
        }
    )

    assert response.status_code == 400


def test_invalid_attachment_caption(client):

    headers = login(client)

    response = client.post(
        "/messages/send-file",
        headers=headers,
        data={
            "receiver_id": 6,
            "content": "Hello\x00World"
        },
        files={
            "file": (
                "report.txt",
                b"Valid document",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400
    assert list(attachments.STORAGE_PATH.iterdir()) == []


def test_attachment_transaction_rollback(client):

    headers = login(client)

    connection = database.get_connection()

    try:
        connection.executescript("""
            CREATE TRIGGER reject_attachment
            BEFORE INSERT ON attachments
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Simulated database error'
                );
            END;
        """)

        connection.commit()

    finally:
        connection.close()

    response = upload(
        client,
        headers,
        "report.txt",
        b"Valid document"
    )

    assert response.status_code == 409

    assert list(attachments.STORAGE_PATH.iterdir()) == []

    connection = database.get_connection()

    try:
        message_count = connection.execute(
            "SELECT COUNT(*) FROM messages"
        ).fetchone()[0]

        attachment_count = connection.execute(
            "SELECT COUNT(*) FROM attachments"
        ).fetchone()[0]

        assert message_count == 0
        assert attachment_count == 0

    finally:
        connection.close()