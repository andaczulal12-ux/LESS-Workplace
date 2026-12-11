import io
import secrets

import pytest

from PIL import Image
from fastapi.testclient import TestClient

from backend import database, security, profile_photo
from backend.main import app
from backend.seed import seed_database


PASSWORD = secrets.token_urlsafe(24)


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "profile_test.db"
    )

    monkeypatch.setattr(
        security,
        "SECRET_KEY",
        secrets.token_hex(32)
    )

    monkeypatch.setattr(
        profile_photo,
        "PHOTO_STORAGE",
        tmp_path / "profiles"
    )

    monkeypatch.setenv(
        "DEMO_USER_PASSWORD",
        PASSWORD
    )

    seed_database()

    with TestClient(app) as test_client:
        yield test_client


def login(client, username="zeynep"):

    response = client.post(
        "/auth/login",
        json={
            "email": username + "@less.example",
            "password": PASSWORD
        }
    )

    assert response.status_code == 200

    return {
        "Authorization":
            "Bearer " + response.json()["access_token"]
    }


def create_image():

    output = io.BytesIO()

    Image.new(
        "RGB",
        (300, 300),
        "blue"
    ).save(output, format="PNG")

    return output.getvalue()


def upload_photo(client, auth):

    return client.post(
        "/profile/photo",
        headers=auth,
        files={
            "file": (
                "profile.png",
                create_image(),
                "image/png"
            )
        }
    )


def test_update_name(client):

    auth = login(client)

    response = client.patch(
        "/profile/me",
        headers=auth,
        json={"full_name": "Updated Name"}
    )

    assert response.status_code == 200

    profile = client.get(
        "/auth/me",
        headers=auth
    ).json()

    assert profile["full_name"] == "Updated Name"


def test_update_without_login(client):

    response = client.patch(
        "/profile/me",
        json={"full_name": "Updated Name"}
    )

    assert response.status_code == 401


def test_cannot_change_role(client):

    response = client.patch(
        "/profile/me",
        headers=login(client),
        json={
            "full_name": "Updated Name",
            "role": "CEO"
        }
    )

    assert response.status_code == 422


def test_cannot_change_email(client):

    response = client.patch(
        "/profile/me",
        headers=login(client),
        json={
            "full_name": "Updated Name",
            "email": "new@example.com"
        }
    )

    assert response.status_code == 422


def test_cannot_change_other_user(client):

    response = client.patch(
        "/profile/me",
        headers=login(client),
        json={
            "full_name": "Updated Name",
            "user_id": 1
        }
    )

    assert response.status_code == 422


def test_empty_name(client):

    response = client.patch(
        "/profile/me",
        headers=login(client),
        json={"full_name": "   "}
    )

    assert response.status_code == 400


def test_photo_upload(client):

    auth = login(client)

    response = upload_photo(client, auth)

    assert response.status_code == 200

    profile = client.get(
        "/auth/me",
        headers=auth
    ).json()

    assert profile["profile_image"]


def test_photo_download(client):

    auth = login(client)

    assert upload_photo(
        client, auth
    ).status_code == 200

    response = client.get(
        "/profile/photo/2",
        headers=auth
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"


def test_photo_dimensions(client):

    auth = login(client)

    assert upload_photo(
        client, auth
    ).status_code == 200

    response = client.get(
        "/profile/photo/2",
        headers=auth
    )

    image = Image.open(
        io.BytesIO(response.content)
    )

    assert image.size == (512, 512)


def test_invalid_photo(client):

    response = client.post(
        "/profile/photo",
        headers=login(client),
        files={
            "file": (
                "fake.png",
                b"not an image",
                "image/png"
            )
        }
    )

    assert response.status_code == 400


def test_photo_upload_without_login(client):

    assert upload_photo(
        client, {}
    ).status_code == 401


def test_photo_download_without_login(client):

    response = client.get(
        "/profile/photo/2"
    )

    assert response.status_code == 401


def test_missing_photo(client):

    response = client.get(
        "/profile/photo/2",
        headers=login(client)
    )

    assert response.status_code == 404


def test_colleague_can_view_photo(client):

    owner = login(client)

    assert upload_photo(
        client, owner
    ).status_code == 200

    colleague = login(client, "aiko")

    response = client.get(
        "/profile/photo/2",
        headers=colleague
    )

    assert response.status_code == 200
