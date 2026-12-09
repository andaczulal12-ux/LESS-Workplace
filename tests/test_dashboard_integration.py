
import os
import secrets

import pytest

from fastapi.testclient import TestClient

from backend import database, security
from backend.main import app
from backend.seed import seed_database


TEST_PASSWORD = secrets.token_urlsafe(24)
TEST_SECRET = secrets.token_hex(32)


@pytest.fixture(scope="module")
def client(tmp_path_factory):

    with pytest.MonkeyPatch.context() as monkeypatch:

        temp_path = tmp_path_factory.mktemp(
            "dashboard_integration"
        )

        monkeypatch.setattr(
            database,
            "DB_PATH",
            temp_path / "test_dashboard.db"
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
            "email": f"{username}@less.example",
            "password": TEST_PASSWORD
        }
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


DASHBOARD_ENDPOINTS = [
    "/auth/me",
    "/auth/permissions",
    "/time/monthly",
    "/time/status",
    "/earnings/monthly",
    "/employees",
    "/inbox?limit=3",
    "/inbox/statistics",
    "/messages/unread",
    "/documents?limit=3"
]


# Frontend Availability

def test_frontend_available(client):

    response = client.get("/app/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


@pytest.mark.parametrize(
    "filename",
    [
        "app.js",
        "api.js",
        "auth.js",
        "login.js",
        "dashboard.js",
        "dashboard-service.js",
        "dashboard-documents.js",
        "dashboard-inbox.js",
        "dashboard-quick-access.js",
        "header.js",
        "profile.js",
        "navigation.js",
        "theme.js"
    ]
)
def test_frontend_javascript(client, filename):

    response = client.get(
        f"/app/js/{filename}"
    )

    assert response.status_code == 200
    assert len(response.content) > 0


@pytest.mark.parametrize(
    "filename",
    [
        "global.css",
        "dashboard.css",
        "dashboard-inbox.css",
        "dashboard-quick-access.css",
        "header.css",
        "profile.css",
        "login-screen.css",
        "responsive.css"
    ]
)
def test_frontend_stylesheets(client, filename):

    response = client.get(
        f"/app/css/{filename}"
    )

    assert response.status_code == 200
    assert len(response.content) > 0


# Authentication

def test_invalid_password(client):

    response = client.post(
        "/auth/login",
        json={
            "email": "zeynep@less.example",
            "password": "invalid-password"
        }
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    DASHBOARD_ENDPOINTS
)
def test_unauthenticated_access(client, endpoint):

    response = client.get(endpoint)

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    DASHBOARD_ENDPOINTS
)
def test_invalid_token(client, endpoint):

    response = client.get(
        endpoint,
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401


# Dashboard Role Integration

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
def test_dashboard_for_all_users(client, username):

    headers = login_as(client, username)

    for endpoint in DASHBOARD_ENDPOINTS:

        response = client.get(
            endpoint,
            headers=headers
        )

        assert response.status_code == 200, (
            f"{username}: {endpoint} "
            f"returned {response.status_code}"
        )


# User Identity

def test_correct_user_identity(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/auth/me",
        headers=headers
    )

    user = response.json()

    assert user["email"] == "zeynep@less.example"
    assert user["role"] == "Manager"
    assert user["department"] == "IT"
    assert "password_hash" not in user


def test_different_user_identity(client):

    headers = login_as(client, "aiko")

    response = client.get(
        "/auth/me",
        headers=headers
    )

    user = response.json()

    assert user["email"] == "aiko@less.example"
    assert user["role"] == "Employee"


# Permissions

def test_employee_permissions(client):

    headers = login_as(client, "aiko")

    response = client.get(
        "/auth/permissions",
        headers=headers
    )

    permissions = response.json()["permissions"]

    assert "view_own_documents" in permissions
    assert "view_own_earnings" in permissions

    assert "manage_users" not in permissions
    assert "manage_employee_documents" not in permissions


def test_hr_permissions(client):

    headers = login_as(client, "priya")

    response = client.get(
        "/auth/permissions",
        headers=headers
    )

    permissions = response.json()["permissions"]

    assert "manage_employee_documents" in permissions
    assert "manage_users" not in permissions


def test_admin_permissions(client):

    headers = login_as(client, "minjun")

    response = client.get(
        "/auth/permissions",
        headers=headers
    )

    permissions = response.json()["permissions"]

    assert "manage_users" in permissions


# Dashboard Response Structure

def test_working_hours_structure(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/time/monthly",
        headers=headers
    )

    data = response.json()

    assert isinstance(data["working_seconds"], int)
    assert isinstance(data["break_seconds"], int)

    assert data["working_seconds"] >= 0
    assert data["break_seconds"] >= 0


def test_work_status_structure(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/time/status",
        headers=headers
    )

    assert response.json()["status"] in [
        "working",
        "on_break",
        "not_working"
    ]


def test_earnings_structure(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/earnings/monthly",
        headers=headers
    )

    data = response.json()

    assert isinstance(data["hourly_wage_cents"], int)
    assert isinstance(data["gross_earnings_cents"], int)

    assert data["gross_earnings_cents"] >= 0


def test_employees_structure(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/employees",
        headers=headers
    )

    employees = response.json()

    assert isinstance(employees, list)
    assert len(employees) == 8

    for employee in employees:

        assert "full_name" in employee
        assert "department" in employee

        assert employee["status"] in [
            "online",
            "offline"
        ]

        assert "password_hash" not in employee


def test_inbox_structure(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/inbox?limit=3",
        headers=headers
    )

    emails = response.json()["emails"]

    assert isinstance(emails, list)
    assert len(emails) <= 3


def test_inbox_statistics_structure(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/inbox/statistics",
        headers=headers
    )

    data = response.json()

    unread = data.get(
        "unread_emails",
        data.get(
            "unread_count",
            data.get("unread")
        )
    )

    assert isinstance(unread, int)
    assert unread >= 0


def test_unread_messages_structure(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/messages/unread",
        headers=headers
    )

    count = response.json()["unread_count"]

    assert isinstance(count, int)
    assert count >= 0


def test_recent_documents_structure(client):

    headers = login_as(client, "zeynep")

    response = client.get(
        "/documents?limit=3",
        headers=headers
    )

    documents = response.json()["documents"]

    assert isinstance(documents, list)
    assert len(documents) <= 3


# Presence

def test_heartbeat(client):

    headers = login_as(client, "zeynep")

    response = client.post(
        "/presence/heartbeat",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_heartbeat_requires_authentication(client):

    response = client.post(
        "/presence/heartbeat"
    )

    assert response.status_code == 401

