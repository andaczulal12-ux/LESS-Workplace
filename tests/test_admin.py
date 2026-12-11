import secrets

import pytest

from fastapi.testclient import TestClient

from backend import database, security
from backend.main import app
from backend.seed import seed_database


PASSWORD = secrets.token_urlsafe(24)


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "admin_test.db"
    )

    monkeypatch.setattr(
        security,
        "SECRET_KEY",
        secrets.token_hex(32)
    )

    monkeypatch.setenv(
        "DEMO_USER_PASSWORD",
        PASSWORD
    )

    seed_database()

    with TestClient(app) as test_client:
        yield test_client


def login(client, username="minjun"):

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


def get_options(client):

    response = client.get(
        "/admin/options",
        headers=login(client)
    )

    assert response.status_code == 200

    return response.json()


def role_id(client, name):

    return next(
        role["id"]
        for role in get_options(client)["roles"]
        if role["name"] == name
    )


def department_id(client, name="IT"):

    return next(
        department["id"]
        for department in get_options(client)["departments"]
        if department["name"] == name
    )


def employee_data(client):

    return {
        "full_name": "Emma Schneider",
        "email": "emma@less.example",
        "password": PASSWORD,
        "position": "Software Developer",
        "role_id": role_id(client, "Employee"),
        "department_id": department_id(client)
    }


def update_data(client):

    return {
        "position": "Senior Developer",
        "role_id": role_id(client, "Employee"),
        "department_id": department_id(client)
    }


def test_admin_can_list_users(client):

    response = client.get(
        "/admin/users",
        headers=login(client)
    )

    assert response.status_code == 200


def test_employee_cannot_list_admin_users(client):

    response = client.get(
        "/admin/users",
        headers=login(client, "aiko")
    )

    assert response.status_code == 403


def test_admin_options(client):

    options = get_options(client)

    assert len(options["roles"]) == 5
    assert len(options["departments"]) == 4


def test_create_employee(client):

    response = client.post(
        "/admin/users",
        headers=login(client),
        json=employee_data(client)
    )

    assert response.status_code == 201
    assert response.json()["email"] == "emma@less.example"


def test_new_employee_can_login(client):

    response = client.post(
        "/admin/users",
        headers=login(client),
        json=employee_data(client)
    )

    assert response.status_code == 201

    assert login(client, "emma")


def test_duplicate_email_rejected(client):

    data = employee_data(client)
    data["email"] = "aiko@less.example"

    response = client.post(
        "/admin/users",
        headers=login(client),
        json=data
    )

    assert response.status_code == 400


@pytest.mark.parametrize(
    "role",
    ["CEO", "IT Admin"]
)
def test_protected_role_creation(client, role):

    data = employee_data(client)
    data["role_id"] = role_id(client, role)

    response = client.post(
        "/admin/users",
        headers=login(client),
        json=data
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "username",
    ["aiko", "zeynep", "priya", "alexander"]
)
def test_non_admin_cannot_create_user(client, username):

    response = client.post(
        "/admin/users",
        headers=login(client, username),
        json=employee_data(client)
    )

    assert response.status_code == 403


def test_invalid_department(client):

    data = employee_data(client)
    data["department_id"] = 99999

    response = client.post(
        "/admin/users",
        headers=login(client),
        json=data
    )

    assert response.status_code == 400


def test_short_password_rejected(client):

    data = employee_data(client)
    data["password"] = "123"

    response = client.post(
        "/admin/users",
        headers=login(client),
        json=data
    )

    assert response.status_code == 422


def test_update_employee(client):

    response = client.patch(
        "/admin/users/6",
        headers=login(client),
        json=update_data(client)
    )

    assert response.status_code == 200
    assert response.json()["position"] == "Senior Developer"


@pytest.mark.parametrize(
    "employee_id",
    [1, 5]
)
def test_protected_accounts(client, employee_id):

    response = client.patch(
        f"/admin/users/{employee_id}",
        headers=login(client),
        json=update_data(client)
    )

    assert response.status_code == 403


def test_employee_cannot_update_users(client):

    response = client.patch(
        "/admin/users/6",
        headers=login(client, "aiko"),
        json=update_data(client)
    )

    assert response.status_code == 403


def test_missing_employee(client):

    response = client.patch(
        "/admin/users/99999",
        headers=login(client),
        json=update_data(client)
    )

    assert response.status_code == 404


def test_role_change_invalidates_session(client):

    old_auth = login(client, "aiko")

    data = update_data(client)
    data["role_id"] = role_id(client, "Manager")

    response = client.patch(
        "/admin/users/6",
        headers=login(client),
        json=data
    )

    assert response.status_code == 200

    response = client.get(
        "/auth/me",
        headers=old_auth
    )

    assert response.status_code == 401


def test_position_change_preserves_session(client):

    auth = login(client, "aiko")

    response = client.patch(
        "/admin/users/6",
        headers=login(client),
        json=update_data(client)
    )

    assert response.status_code == 200

    response = client.get(
        "/auth/me",
        headers=auth
    )

    assert response.status_code == 200


def test_cannot_set_salary(client):

    data = update_data(client)
    data["hourly_wage_cents"] = 999999

    response = client.patch(
        "/admin/users/6",
        headers=login(client),
        json=data
    )

    assert response.status_code == 422
