import secrets

import pytest
from fastapi.testclient import TestClient

from backend import database, security
from backend.main import app
from backend.seed import seed_database


TEST_PASSWORD = secrets.token_urlsafe(24)
TEST_SECRET = secrets.token_hex(32)


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test_messages.db"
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

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def send(client, headers, receiver_id, content):

    return client.post(
        "/messages/send",
        headers=headers,
        json={
            "receiver_id": receiver_id,
            "content": content
        }
    )


def test_send_message(client):

    headers = login_as(client, "zeynep")

    response = send(client, headers, 6, "Hello Aiko!")

    assert response.status_code == 201

    message = response.json()

    assert message["sender_id"] == 2
    assert message["receiver_id"] == 6
    assert message["content"] == "Hello Aiko!"
    assert message["read_at"] is None


def test_send_without_login(client):

    response = send(client, {}, 6, "Hello!")

    assert response.status_code == 401


def test_empty_message(client):

    headers = login_as(client, "zeynep")

    response = send(client, headers, 6, "   ")

    assert response.status_code == 400


def test_message_too_long(client):

    headers = login_as(client, "zeynep")

    response = send(client, headers, 6, "a" * 5001)

    assert response.status_code == 422


def test_message_to_self(client):

    headers = login_as(client, "zeynep")

    response = send(client, headers, 2, "Hello!")

    assert response.status_code == 400


def test_nonexistent_receiver(client):

    headers = login_as(client, "zeynep")

    response = send(client, headers, 99999, "Hello!")

    assert response.status_code == 404


def test_sender_identity_cannot_be_faked(client):

    headers = login_as(client, "aiko")

    response = client.post(
        "/messages/send",
        headers=headers,
        json={
            "sender_id": 1,
            "receiver_id": 2,
            "content": "Fake CEO message"
        }
    )

    assert response.status_code == 422


def test_conversation_history(client):

    zeynep = login_as(client, "zeynep")
    aiko = login_as(client, "aiko")

    assert send(client, zeynep, 6, "Hello!").status_code == 201
    assert send(client, aiko, 2, "Hi!").status_code == 201

    response = client.get(
        "/messages/conversation/6",
        headers=zeynep
    )

    assert response.status_code == 200

    messages = response.json()

    assert len(messages) == 2
    assert messages[0]["content"] == "Hello!"
    assert messages[1]["content"] == "Hi!"


def test_conversation_pagination(client):

    headers = login_as(client, "zeynep")

    for number in range(5):

        response = send(
            client,
            headers,
            6,
            f"Message {number}"
        )

        assert response.status_code == 201

    response = client.get(
        "/messages/conversation/6?limit=2",
        headers=headers
    )

    assert response.status_code == 200

    messages = response.json()

    assert len(messages) == 2
    assert messages[0]["content"] == "Message 3"

    before_id = messages[0]["id"]

    response = client.get(
        f"/messages/conversation/6?limit=2&before_id={before_id}",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["content"] == "Message 1"


def test_conversation_list(client):

    zeynep = login_as(client, "zeynep")
    aiko = login_as(client, "aiko")

    assert send(client, zeynep, 6, "First").status_code == 201
    assert send(client, zeynep, 6, "Second").status_code == 201

    response = client.get(
        "/messages/conversations",
        headers=aiko
    )

    assert response.status_code == 200

    conversations = response.json()

    assert len(conversations) == 1
    assert conversations[0]["employee_id"] == 2
    assert conversations[0]["last_message"] == "Second"
    assert conversations[0]["unread_count"] == 2


def test_unread_count(client):

    zeynep = login_as(client, "zeynep")
    aiko = login_as(client, "aiko")

    assert send(client, zeynep, 6, "Message 1").status_code == 201
    assert send(client, zeynep, 6, "Message 2").status_code == 201

    response = client.get(
        "/messages/unread",
        headers=aiko
    )

    assert response.status_code == 200
    assert response.json()["unread_count"] == 2


def test_mark_messages_as_read(client):

    zeynep = login_as(client, "zeynep")
    aiko = login_as(client, "aiko")

    message = send(
        client, zeynep, 6, "Read this!"
    ).json()

    response = client.post(
        "/messages/conversation/2/read",
        headers=aiko,
        json={"up_to_id": message["id"]}
    )

    assert response.status_code == 200
    assert response.json()["marked_as_read"] == 1

    response = client.get(
        "/messages/unread",
        headers=aiko
    )

    assert response.json()["unread_count"] == 0

    response = client.get(
        "/messages/conversation/6",
        headers=zeynep
    )

    assert response.json()[0]["read_at"] is not None


def test_newer_messages_remain_unread(client):

    zeynep = login_as(client, "zeynep")
    aiko = login_as(client, "aiko")

    first = send(client, zeynep, 6, "First").json()
    send(client, zeynep, 6, "Second")

    response = client.post(
        "/messages/conversation/2/read",
        headers=aiko,
        json={"up_to_id": first["id"]}
    )

    assert response.status_code == 200
    assert response.json()["marked_as_read"] == 1

    response = client.get(
        "/messages/unread",
        headers=aiko
    )

    assert response.json()["unread_count"] == 1


@pytest.mark.parametrize(
    "username",
    ["alexander", "minjun", "lucas"]
)
def test_private_conversation_security(client, username):

    zeynep = login_as(client, "zeynep")

    assert send(
        client, zeynep, 6, "Private information"
    ).status_code == 201

    outsider = login_as(client, username)

    for employee_id in [2, 6]:

        response = client.get(
            f"/messages/conversation/{employee_id}",
            headers=outsider
        )

        assert response.status_code == 200
        assert response.json() == []

    response = client.get(
        "/messages/conversations",
        headers=outsider
    )

    assert response.status_code == 200
    assert response.json() == []


def test_sender_cannot_mark_message_as_read(client):

    zeynep = login_as(client, "zeynep")

    message = send(
        client, zeynep, 6, "Hello!"
    ).json()

    response = client.post(
        "/messages/conversation/6/read",
        headers=zeynep,
        json={"up_to_id": message["id"]}
    )

    assert response.status_code == 200
    assert response.json()["marked_as_read"] == 0


def test_outsider_cannot_mark_message_as_read(client):

    zeynep = login_as(client, "zeynep")
    alexander = login_as(client, "alexander")

    message = send(
        client, zeynep, 6, "Private message"
    ).json()

    response = client.post(
        "/messages/conversation/2/read",
        headers=alexander,
        json={"up_to_id": message["id"]}
    )

    assert response.status_code == 200
    assert response.json()["marked_as_read"] == 0

    aiko = login_as(client, "aiko")

    response = client.get(
        "/messages/unread",
        headers=aiko
    )

    assert response.json()["unread_count"] == 1


def test_conversation_without_login(client):

    response = client.get(
        "/messages/conversation/6"
    )

    assert response.status_code == 401


def test_conversation_list_without_login(client):

    response = client.get(
        "/messages/conversations"
    )

    assert response.status_code == 401


def test_unread_without_login(client):

    response = client.get("/messages/unread")

    assert response.status_code == 401


def test_read_without_login(client):

    response = client.post(
        "/messages/conversation/2/read",
        json={"up_to_id": 1}
    )

    assert response.status_code == 401