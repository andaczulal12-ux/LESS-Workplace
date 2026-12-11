import os
import shutil

import pytest

from fastapi.testclient import TestClient

from backend import security
from backend import demo_sessions
from backend import demo_workspace
from backend import demo_cleanup
from backend.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setenv("LESS_DEMO_MODE", "true")

    monkeypatch.setattr(
        security,
        "SECRET_KEY",
        "isolated-demo-test-secret-key-2026"
    )

    sessions = tmp_path / "sessions"
    sessions.mkdir()

    monkeypatch.setattr(
        demo_sessions, "DEMO_ROOT", sessions
    )

    monkeypatch.setattr(
        demo_workspace, "DEMO_ROOT", sessions
    )

    monkeypatch.setattr(
        demo_cleanup, "DEMO_ROOT", sessions
    )

    from backend.login_rate_limit import attempts, global_attempts

    attempts.clear()
    global_attempts.clear()

    with TestClient(app) as test_client:
        yield test_client


def login(client):

    response = client.post(
        "/auth/login",
        json={
            "email": "zeynep@less.example",
            "password": "LessDemo2026!"
        }
    )

    assert response.status_code == 200, response.text

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def test_separate_visitor_workspaces(client):

    visitor_a = login(client)
    visitor_b = login(client)

    token_a = visitor_a["Authorization"].split(" ")[1]
    token_b = visitor_b["Authorization"].split(" ")[1]

    payload_a = security.decode_access_token(token_a)
    payload_b = security.decode_access_token(token_b)

    assert payload_a["workspace"] != payload_b["workspace"]


def test_message_isolation(client):

    visitor_a = login(client)
    visitor_b = login(client)

    message = "Private visitor A test message"

    response = client.post(
        "/messages/send",
        headers=visitor_a,
        json={
            "receiver_id": 6,
            "content": message
        }
    )

    assert response.status_code == 201, response.text

    response_a = client.get(
        "/messages/conversation/6",
        headers=visitor_a
    )

    response_b = client.get(
        "/messages/conversation/6",
        headers=visitor_b
    )

    assert response_a.status_code == 200
    assert response_b.status_code == 200

    assert message in response_a.text
    assert message not in response_b.text


def test_unauthenticated_access(client):

    response = client.get("/documents")

    assert response.status_code == 401


def test_local_token_rejected(client):

    token = security.create_access_token(2, 1)

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 401


def test_demo_profile_protection(client):

    headers = login(client)

    response = client.patch(
        "/profile/me",
        headers=headers,
        json={"full_name": "Changed Name"}
    )

    assert response.status_code == 403


def test_attachment_isolation(client):

    visitor_a = login(client)
    visitor_b = login(client)

    response = client.post(
        "/messages/send-file",
        headers=visitor_a,
        data={
            "receiver_id": 6,
            "content": "Isolation test"
        },
        files={
            "file": (
                "private.txt",
                b"Visitor A private file",
                "text/plain"
            )
        }
    )

    assert response.status_code == 201, response.text

    attachment_id = response.json()["attachments"][0]["id"]

    url = f"/messages/attachments/{attachment_id}/download"

    response_a = client.get(url, headers=visitor_a)
    response_b = client.get(url, headers=visitor_b)

    assert response_a.status_code == 200
    assert response_a.content == b"Visitor A private file"
    assert response_b.status_code == 404


def test_expired_workspace(client):

    import time

    headers = login(client)

    token = headers["Authorization"].split(" ")[1]

    payload = security.decode_access_token(token)

    workspace = demo_sessions.get_session_path(
        payload["workspace"]
    )

    (workspace / "created_at.txt").write_text(
        str(time.time() - 7200),
        encoding="utf-8"
    )

    response = client.get(
        "/auth/me",
        headers=headers
    )

    assert response.status_code == 401


def test_modified_token_rejected(client):

    import base64
    import json

    headers = login(client)

    token = headers["Authorization"].split(" ")[1]

    parts = token.split(".")

    payload = security.decode_access_token(token)
    payload["workspace"] = "a" * 64

    parts[1] = base64.urlsafe_b64encode(
        json.dumps(payload).encode()
    ).decode().rstrip("=")

    modified_token = ".".join(parts)

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {modified_token}"
        }
    )

    assert response.status_code == 401

def test_demo_login_without_local_users(client, tmp_path, monkeypatch):
    from backend import database

    empty_database = tmp_path / "empty-local.db"

    monkeypatch.setattr(
        database,
        "DB_PATH",
        empty_database
    )

    database.init_database()

    connection = database.get_connection()

    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        assert count == 0
    finally:
        connection.close()

    headers = login(client)

    response = client.get(
        "/auth/me",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["email"] == "zeynep@less.example"
