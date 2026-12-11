import secrets

import pytest
from fastapi.testclient import TestClient

from backend import database, security
from backend.main import app
from backend.seed import seed_database


OLD_PASSWORD = secrets.token_urlsafe(24)
NEW_PASSWORD = secrets.token_urlsafe(24)


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "session_test.db"
    )

    monkeypatch.setattr(
        security,
        "SECRET_KEY",
        secrets.token_hex(32)
    )

    monkeypatch.setenv(
        "DEMO_USER_PASSWORD",
        OLD_PASSWORD
    )

    seed_database()

    with TestClient(app) as test_client:
        yield test_client


def login(client, password=OLD_PASSWORD,
          username="zeynep"):

    return client.post(
        "/auth/login",
        json={
            "email": username + "@less.example",
            "password": password
        }
    )


def headers(response):

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def change_password(client, auth):

    return client.post(
        "/profile/password",
        headers=auth,
        json={
            "current_password": OLD_PASSWORD,
            "new_password": NEW_PASSWORD
        }
    )


def test_valid_token(client):

    auth = headers(login(client))

    assert client.get(
        "/auth/me",
        headers=auth
    ).status_code == 200


def test_token_contains_version(client):

    response = login(client)

    assert response.status_code == 200

    payload = security.decode_access_token(
        response.json()["access_token"]
    )

    assert payload["ver"] == 1


def test_password_change(client):

    auth = headers(login(client))

    assert change_password(
        client, auth
    ).status_code == 200


def test_old_token_invalidated(client):

    auth = headers(login(client))

    assert change_password(
        client, auth
    ).status_code == 200

    assert client.get(
        "/auth/me",
        headers=auth
    ).status_code == 401


def test_old_password_rejected(client):

    auth = headers(login(client))

    assert change_password(
        client, auth
    ).status_code == 200

    assert login(
        client, OLD_PASSWORD
    ).status_code == 401


def test_new_password_accepted(client):

    auth = headers(login(client))

    assert change_password(
        client, auth
    ).status_code == 200

    new_auth = headers(
        login(client, NEW_PASSWORD)
    )

    assert client.get(
        "/auth/me",
        headers=new_auth
    ).status_code == 200


def test_new_token_version(client):

    auth = headers(login(client))

    assert change_password(
        client, auth
    ).status_code == 200

    response = login(client, NEW_PASSWORD)

    assert response.status_code == 200

    payload = security.decode_access_token(
        response.json()["access_token"]
    )

    assert payload["ver"] == 2


def test_other_user_session_unaffected(client):

    zeynep = headers(login(client))

    aiko = headers(
        login(client, username="aiko")
    )

    assert change_password(
        client, zeynep
    ).status_code == 200

    assert client.get(
        "/auth/me",
        headers=aiko
    ).status_code == 200


def test_wrong_current_password(client):

    auth = headers(login(client))

    response = client.post(
        "/profile/password",
        headers=auth,
        json={
            "current_password": "incorrect",
            "new_password": NEW_PASSWORD
        }
    )

    assert response.status_code == 400

    assert client.get(
        "/auth/me",
        headers=auth
    ).status_code == 200


def test_password_change_without_login(client):

    response = client.post(
        "/profile/password",
        json={
            "current_password": OLD_PASSWORD,
            "new_password": NEW_PASSWORD
        }
    )

    assert response.status_code == 401


def test_multiple_old_sessions_invalidated(client):

    first = headers(login(client))
    second = headers(login(client))

    assert change_password(
        client, first
    ).status_code == 200

    for auth in [first, second]:

        assert client.get(
            "/auth/me",
            headers=auth
        ).status_code == 401
