import secrets

import pytest

from fastapi.testclient import TestClient

from backend import database, security

from backend.seed import seed_database

from backend.seed_inbox import seed_inbox

from backend.main import app


TEST_PASSWORD = "InboxTest2026!"


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test_less.db"
    )

    monkeypatch.setattr(
        security,
        "SECRET_KEY",
        secrets.token_hex(32)
    )

    monkeypatch.setenv(
        "DEMO_USER_PASSWORD",
        TEST_PASSWORD
    )

    seed_database()

    seed_inbox()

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


def get_email(client, headers, department):

    response = client.get(
        "/inbox",
        headers=headers
    )

    assert response.status_code == 200

    return next(
        email
        for email in response.json()["emails"]
        if email["department"] == department
    )


def get_department_id(name):

    connection = database.get_connection()

    try:

        department = connection.execute(
            """
            SELECT id
            FROM departments
            WHERE name = ?
            """,
            (name,)
        ).fetchone()

        return department["id"]

    finally:

        connection.close()


@pytest.mark.parametrize(
    "username,expected_count",
    [
        ("alexander", 18),
        ("zeynep", 4),
        ("priya", 4),
        ("omar", 4),
        ("minjun", 4),
        ("aiko", 4),
        ("sofia", 4),
        ("lucas", 4)
    ]
)
def test_inbox_access(
    client,
    username,
    expected_count
):

    headers = login_as(client, username)

    response = client.get(
        "/inbox",
        headers=headers
    )

    assert response.status_code == 200

    assert (
        response.json()["total_count"]
        == expected_count
    )


def test_ceo_unassigned_emails(client):

    headers = login_as(client, "alexander")

    response = client.get(
        "/inbox",
        headers=headers,
        params={"unassigned_only": True}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 4


def test_employee_unassigned_emails(client):

    headers = login_as(client, "aiko")

    response = client.get(
        "/inbox",
        headers=headers,
        params={"unassigned_only": True}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 0


def test_search_by_subject(client):

    headers = login_as(client, "alexander")

    response = client.get(
        "/inbox",
        headers=headers,
        params={"search": "System unavailable"}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 1


def test_search_by_sender(client):

    headers = login_as(client, "alexander")

    response = client.get(
        "/inbox",
        headers=headers,
        params={"search": "Daniel Brooks"}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 1


def test_search_by_body(client):

    headers = login_as(client, "alexander")

    response = client.get(
        "/inbox",
        headers=headers,
        params={"search": "losing revenue"}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 1


@pytest.mark.parametrize(
    "search",
    [
        "%",
        "_",
        "' OR 1=1 --",
        "'; DROP TABLE customer_emails; --"
    ]
)
def test_safe_search(client, search):

    headers = login_as(client, "alexander")

    response = client.get(
        "/inbox",
        headers=headers,
        params={"search": search}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 0


def test_search_department_isolation(client):

    headers = login_as(client, "aiko")

    response = client.get(
        "/inbox",
        headers=headers,
        params={"search": "Enterprise pricing"}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 0


def test_department_filter_isolation(client):

    headers = login_as(client, "aiko")

    sales_id = get_department_id("Sales")

    response = client.get(
        "/inbox",
        headers=headers,
        params={"department_id": sales_id}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 0


def test_spoofed_user_id(client):

    headers = login_as(client, "aiko")

    response = client.get(
        "/inbox",
        headers=headers,
        params={"user_id": 1}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 4


def test_pagination(client):

    headers = login_as(client, "alexander")

    first = client.get(
        "/inbox",
        headers=headers,
        params={"limit": 5, "offset": 0}
    ).json()

    second = client.get(
        "/inbox",
        headers=headers,
        params={"limit": 5, "offset": 5}
    ).json()

    assert first["total_count"] == 18

    assert len(first["emails"]) == 5

    assert first["has_more"] is True

    first_ids = {
        email["id"]
        for email in first["emails"]
    }

    second_ids = {
        email["id"]
        for email in second["emails"]
    }

    assert first_ids.isdisjoint(second_ids)


def test_email_detail(client):

    headers = login_as(client, "aiko")

    email = get_email(client, headers, "IT")

    response = client.get(
        f"/inbox/{email['id']}",
        headers=headers
    )

    assert response.status_code == 200

    assert "body" in response.json()

    assert response.json()["department"] == "IT"


def test_list_does_not_expose_full_body(client):

    headers = login_as(client, "alexander")

    response = client.get(
        "/inbox",
        headers=headers
    )

    assert response.status_code == 200

    for email in response.json()["emails"]:

        assert "body" not in email


def test_cross_department_detail_denied(client):

    ceo = login_as(client, "alexander")

    employee = login_as(client, "aiko")

    email = get_email(client, ceo, "Sales")

    response = client.get(
        f"/inbox/{email['id']}",
        headers=employee
    )

    assert response.status_code == 404


def test_missing_email(client):

    headers = login_as(client, "alexander")

    response = client.get(
        "/inbox/999999",
        headers=headers
    )

    assert response.status_code == 404


def test_mark_read(client):

    headers = login_as(client, "aiko")

    email = get_email(client, headers, "IT")

    response = client.post(
        f"/inbox/{email['id']}/read",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["is_read"] is True

    detail = client.get(
        f"/inbox/{email['id']}",
        headers=headers
    ).json()

    assert detail["is_read"] is True


def test_mark_unread(client):

    headers = login_as(client, "aiko")

    email = get_email(client, headers, "IT")

    client.post(
        f"/inbox/{email['id']}/read",
        headers=headers
    )

    response = client.post(
        f"/inbox/{email['id']}/unread",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["is_read"] is False

    detail = client.get(
        f"/inbox/{email['id']}",
        headers=headers
    ).json()

    assert detail["is_read"] is False


def test_read_status_isolation(client):

    aiko = login_as(client, "aiko")

    zeynep = login_as(client, "zeynep")

    email = get_email(client, aiko, "IT")

    response = client.post(
        f"/inbox/{email['id']}/read",
        headers=aiko
    )

    assert response.status_code == 200

    detail = client.get(
        f"/inbox/{email['id']}",
        headers=zeynep
    ).json()

    assert detail["is_read"] is False


def test_read_idempotency(client):

    headers = login_as(client, "aiko")

    email = get_email(client, headers, "IT")

    first = client.post(
        f"/inbox/{email['id']}/read",
        headers=headers
    ).json()

    second = client.post(
        f"/inbox/{email['id']}/read",
        headers=headers
    ).json()

    assert first == second


def test_unread_filter(client):

    headers = login_as(client, "aiko")

    email = get_email(client, headers, "IT")

    client.post(
        f"/inbox/{email['id']}/read",
        headers=headers
    )

    response = client.get(
        "/inbox",
        headers=headers,
        params={"unread_only": True}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 3


@pytest.mark.parametrize(
    "action",
    ["read", "unread"]
)
def test_cross_department_read_denied(
    client,
    action
):

    ceo = login_as(client, "alexander")

    employee = login_as(client, "aiko")

    email = get_email(client, ceo, "Sales")

    response = client.post(
        f"/inbox/{email['id']}/{action}",
        headers=employee
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "username,department",
    [
        ("alexander", "Sales"),
        ("zeynep", "IT"),
        ("omar", "Sales"),
        ("priya", "Human Resources")
    ]
)
def test_authorized_priority_update(
    client,
    username,
    department
):

    headers = login_as(client, username)

    email = get_email(
        client,
        headers,
        department
    )

    response = client.patch(
        f"/inbox/{email['id']}/priority",
        headers=headers,
        json={"priority": "urgent"}
    )

    assert response.status_code == 200

    assert response.json()["priority"] == "urgent"

    assert response.json()["changed"] is True

    detail = client.get(
        f"/inbox/{email['id']}",
        headers=headers
    ).json()

    assert detail["priority"] == "urgent"


@pytest.mark.parametrize(
    "username,department",
    [
        ("aiko", "IT"),
        ("minjun", "IT"),
        ("sofia", "Human Resources"),
        ("lucas", "Sales")
    ]
)
def test_unauthorized_priority_update(
    client,
    username,
    department
):

    headers = login_as(client, username)

    email = get_email(
        client,
        headers,
        department
    )

    response = client.patch(
        f"/inbox/{email['id']}/priority",
        headers=headers,
        json={"priority": "urgent"}
    )

    assert response.status_code == 403


def test_manager_cross_department_priority(client):

    ceo = login_as(client, "alexander")

    manager = login_as(client, "zeynep")

    email = get_email(client, ceo, "Sales")

    response = client.patch(
        f"/inbox/{email['id']}/priority",
        headers=manager,
        json={"priority": "urgent"}
    )

    assert response.status_code == 404


def test_invalid_priority(client):

    headers = login_as(client, "alexander")

    email = get_email(client, headers, "IT")

    response = client.patch(
        f"/inbox/{email['id']}/priority",
        headers=headers,
        json={"priority": "critical"}
    )

    assert response.status_code == 422


def test_priority_filter(client):

    headers = login_as(client, "alexander")

    email = get_email(client, headers, "IT")

    client.patch(
        f"/inbox/{email['id']}/priority",
        headers=headers,
        json={"priority": "urgent"}
    )

    response = client.get(
        "/inbox",
        headers=headers,
        params={"priority": "urgent"}
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 1


def test_ceo_department_assignment(client):

    headers = login_as(client, "alexander")

    email = get_email(client, headers, "Sales")

    it_id = get_department_id("IT")

    response = client.patch(
        f"/inbox/{email['id']}/department",
        headers=headers,
        json={"department_id": it_id}
    )

    assert response.status_code == 200

    assert response.json()["department"] == "IT"

    assert response.json()["changed"] is True


@pytest.mark.parametrize(
    "username",
    [
        "zeynep",
        "omar",
        "priya",
        "minjun",
        "aiko",
        "sofia",
        "lucas"
    ]
)
def test_department_assignment_denied(
    client,
    username
):

    ceo = login_as(client, "alexander")

    headers = login_as(client, username)

    email = get_email(client, ceo, "Sales")

    response = client.patch(
        f"/inbox/{email['id']}/department",
        headers=headers,
        json={
            "department_id":
                get_department_id("IT")
        }
    )

    assert response.status_code == 403


def test_access_changes_after_assignment(client):

    ceo = login_as(client, "alexander")

    aiko = login_as(client, "aiko")

    lucas = login_as(client, "lucas")

    email = get_email(client, ceo, "Sales")

    before = client.get(
        f"/inbox/{email['id']}",
        headers=lucas
    )

    assert before.status_code == 200

    response = client.patch(
        f"/inbox/{email['id']}/department",
        headers=ceo,
        json={
            "department_id":
                get_department_id("IT")
        }
    )

    assert response.status_code == 200

    old_department = client.get(
        f"/inbox/{email['id']}",
        headers=lucas
    )

    new_department = client.get(
        f"/inbox/{email['id']}",
        headers=aiko
    )

    assert old_department.status_code == 404

    assert new_department.status_code == 200


def test_assignment_resets_read_status(client):

    ceo = login_as(client, "alexander")

    email = get_email(client, ceo, "Sales")

    client.post(
        f"/inbox/{email['id']}/read",
        headers=ceo
    )

    response = client.patch(
        f"/inbox/{email['id']}/department",
        headers=ceo,
        json={
            "department_id":
                get_department_id("IT")
        }
    )

    assert response.status_code == 200

    detail = client.get(
        f"/inbox/{email['id']}",
        headers=ceo
    ).json()

    assert detail["is_read"] is False


def test_same_department_preserves_read_status(client):

    headers = login_as(client, "alexander")

    email = get_email(client, headers, "IT")

    client.post(
        f"/inbox/{email['id']}/read",
        headers=headers
    )

    response = client.patch(
        f"/inbox/{email['id']}/department",
        headers=headers,
        json={
            "department_id":
                get_department_id("IT")
        }
    )

    assert response.status_code == 200

    assert response.json()["changed"] is False

    detail = client.get(
        f"/inbox/{email['id']}",
        headers=headers
    ).json()

    assert detail["is_read"] is True


def test_remove_department(client):

    headers = login_as(client, "alexander")

    email = get_email(client, headers, "IT")

    response = client.patch(
        f"/inbox/{email['id']}/department",
        headers=headers,
        json={"department_id": None}
    )

    assert response.status_code == 200

    assert response.json()["department_id"] is None


def test_invalid_department_assignment(client):

    headers = login_as(client, "alexander")

    email = get_email(client, headers, "IT")

    response = client.patch(
        f"/inbox/{email['id']}/department",
        headers=headers,
        json={"department_id": 999999}
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "username,total,unassigned",
    [
        ("alexander", 18, 4),
        ("aiko", 4, 0),
        ("lucas", 4, 0),
        ("priya", 4, 0)
    ]
)
def test_inbox_statistics(
    client,
    username,
    total,
    unassigned
):

    headers = login_as(client, username)

    response = client.get(
        "/inbox/statistics",
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_emails"] == total

    assert result["unread_emails"] == total

    assert result["unassigned_emails"] == unassigned

    assert result["ai_processed_emails"] == 0

    assert sum(
        item["email_count"]
        for item in result["departments"]
    ) == total


def test_statistics_after_read(client):

    headers = login_as(client, "aiko")

    email = get_email(client, headers, "IT")

    client.post(
        f"/inbox/{email['id']}/read",
        headers=headers
    )

    result = client.get(
        "/inbox/statistics",
        headers=headers
    ).json()

    assert result["read_emails"] == 1

    assert result["unread_emails"] == 3


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("GET", "/inbox", None),
        ("GET", "/inbox/statistics", None),
        ("GET", "/inbox/1", None),
        ("POST", "/inbox/1/read", None),
        ("POST", "/inbox/1/unread", None),
        (
            "PATCH",
            "/inbox/1/priority",
            {"priority": "urgent"}
        ),
        (
            "PATCH",
            "/inbox/1/department",
            {"department_id": 1}
        )
    ]
)
def test_unauthenticated_access(
    client,
    method,
    path,
    body
):

    response = client.request(
        method,
        path,
        json=body
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"priority": "invalid"},
        {"status": "invalid"},
        {"department_id": -1},
        {"search": "A" * 201}
    ]
)
def test_invalid_query_parameters(client, params):

    headers = login_as(client, "alexander")

    response = client.get(
        "/inbox",
        headers=headers,
        params=params
    )

    assert response.status_code == 422


def test_conflicting_department_filters(client):

    headers = login_as(client, "alexander")

    response = client.get(
        "/inbox",
        headers=headers,
        params={
            "department_id": 1,
            "unassigned_only": True
        }
    )

    assert response.status_code == 400


def test_priority_request_rejects_extra_fields(client):

    headers = login_as(client, "alexander")

    email = get_email(client, headers, "IT")

    response = client.patch(
        f"/inbox/{email['id']}/priority",
        headers=headers,
        json={
            "priority": "urgent",
            "user_id": 1
        }
    )

    assert response.status_code == 422


def test_seed_idempotency(client):

    seed_inbox()

    seed_inbox()

    headers = login_as(client, "alexander")

    response = client.get(
        "/inbox",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 18