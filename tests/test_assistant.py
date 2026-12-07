from unittest.mock import patch

import pytest

from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.main import app, get_current_user

from backend.assistant_schemas import (
    AssistantIntent,
    AssistantRequest
)

from backend.assistant_intent import validate_intent

from backend.assistant_service import ask_assistant

from backend.assistant_employees import find_employees

from backend.assistant_documents import find_documents

from backend.assistant_time import get_working_hours

from backend.assistant_earnings import get_personal_earnings

from backend.assistant_navigation import get_navigation


USER = {
    "id": 6,
    "full_name": "Aiko Tanaka",
    "role": "Employee",
    "department": "IT"
}


@pytest.fixture
def client():

    app.dependency_overrides[get_current_user] = (
        lambda: USER.copy()
    )

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def ai_enabled(monkeypatch):

    monkeypatch.setenv(
        "GEMINI_API_KEY",
        "mock-test-key"
    )


# REQUEST VALIDATION


@pytest.mark.parametrize(
    "message",
    ["", " ", "\n", "a" * 2001]
)
def test_invalid_messages(message):

    with pytest.raises(ValidationError):

        AssistantRequest(message=message)


def test_valid_message():

    request = AssistantRequest(
        message="Find my payslip."
    )

    assert request.message == "Find my payslip."


def test_message_trimmed():

    request = AssistantRequest(
        message="  Hello Lessie  "
    )

    assert request.message == "Hello Lessie"


def test_extra_user_id_rejected():

    with pytest.raises(ValidationError):

        AssistantRequest(
            message="Find my documents",
            user_id=1
        )


def test_invalid_message_type():

    with pytest.raises(ValidationError):

        AssistantRequest(message=123)


# INTENT VALIDATION


@pytest.mark.parametrize(
    "intent",
    [
        "delete_user",
        "execute_sql",
        "change_role",
        "read_password"
    ]
)
def test_unknown_intents(intent):

    with pytest.raises(ValidationError):

        AssistantIntent(intent=intent)


@pytest.mark.parametrize(
    "target",
    [
        "admin",
        "hr",
        "https://example.com",
        "../admin",
        "javascript:alert(1)"
    ]
)
def test_invalid_targets(target):

    with pytest.raises(ValidationError):

        AssistantIntent(
            intent="navigate",
            target=target
        )


@pytest.mark.parametrize(
    "intent",
    [
        "find_employee",
        "find_document"
    ]
)
def test_missing_search_query(intent):

    with pytest.raises(ValueError):

        validate_intent(
            AssistantIntent(intent=intent)
        )


@pytest.mark.parametrize(
    "intent",
    [
        "get_working_hours",
        "get_earnings"
    ]
)
def test_missing_period(intent):

    with pytest.raises(ValueError):

        validate_intent(
            AssistantIntent(intent=intent)
        )


def test_missing_specific_month():

    with pytest.raises(ValueError):

        validate_intent(
            AssistantIntent(
                intent="get_earnings",
                period="specific_month"
            )
        )


@pytest.mark.parametrize("month", [0, 13, -1])
def test_invalid_month(month):

    with pytest.raises(ValidationError):

        AssistantIntent(
            intent="get_earnings",
            period="specific_month",
            year=2026,
            month=month
        )


def test_unexpected_date():

    with pytest.raises(ValueError):

        validate_intent(
            AssistantIntent(
                intent="get_earnings",
                period="today",
                year=2026
            )
        )


def test_unexpected_navigation_target():

    with pytest.raises(ValueError):

        validate_intent(
            AssistantIntent(
                intent="general_help",
                target="documents"
            )
        )


def test_missing_navigation_target():

    with pytest.raises(ValueError):

        validate_intent(
            AssistantIntent(intent="navigate")
        )


def test_unexpected_search_query():

    with pytest.raises(ValueError):

        validate_intent(
            AssistantIntent(
                intent="general_help",
                search_query="unexpected"
            )
        )


def test_extra_intent_fields_rejected():

    with pytest.raises(ValidationError):

        AssistantIntent(
            intent="find_document",
            search_query="Payslip",
            user_id=1
        )


# EMPLOYEE SEARCH


def test_employee_search():

    employee = {
        "id": 2,
        "full_name": "Zeynep Yılmaz",
        "position": "IT Manager",
        "department": "IT",
        "email": "zeynep@less.example",
        "profile_image": None,
        "password_hash": "private",
        "hourly_wage_cents": 4200
    }

    with patch(
        "backend.assistant_employees.search_employees",
        return_value=[employee]
    ):

        result = find_employees(
            USER,
            "IT Manager"
        )

    assert result["total_count"] == 1

    assert result["employees"][0]["id"] == 2

    assert "password_hash" not in result["employees"][0]

    assert "hourly_wage_cents" not in result["employees"][0]


def test_employee_search_empty():

    with patch(
        "backend.assistant_employees.search_employees",
        return_value=[]
    ):

        result = find_employees(
            USER,
            "Unknown Employee"
        )

    assert result["total_count"] == 0


def test_employee_search_limit():

    employees = [
        {
            "id": i,
            "full_name": f"Employee {i}",
            "position": "Developer",
            "department": "IT",
            "email": f"user{i}@less.example",
            "profile_image": None
        }
        for i in range(20)
    ]

    with patch(
        "backend.assistant_employees.search_employees",
        return_value=employees
    ):

        result = find_employees(
            USER,
            "Developer"
        )

    assert result["returned_count"] == 10

    assert result["total_count"] == 20

    assert result["has_more"] is True


# DOCUMENT SECURITY


def test_document_search_uses_authenticated_user():

    with patch(
        "backend.assistant_documents.search_documents",
        return_value={
            "documents": [],
            "total_count": 0,
            "has_more": False
        }
    ) as search:

        find_documents(
            USER,
            "Payslip"
        )

        assert search.call_args.kwargs["user_id"] == 6


def test_document_download_url():

    document = {
        "id": 12,
        "title": "November Payslip 2026",
        "description": "Demo payslip",
        "category": "Payslips",
        "scope": "personal",
        "original_filename": "payslip.pdf",
        "file_size": 1024,
        "created_at": "2026-12-01",
        "stored_filename": "private-storage.pdf"
    }

    with patch(
        "backend.assistant_documents.search_documents",
        return_value={
            "documents": [document],
            "total_count": 1,
            "has_more": False
        }
    ):

        result = find_documents(
            USER,
            "Payslip"
        )

    returned = result["documents"][0]

    assert returned["download_url"] == (
        "/documents/12/download"
    )

    assert "stored_filename" not in returned


@pytest.mark.parametrize("query", ["", " ", "a" * 201])
def test_invalid_document_search(query):

    with pytest.raises(ValueError):

        find_documents(USER, query)


# WORKING HOURS SECURITY


def test_daily_working_hours():

    with patch(
        "backend.assistant_time.get_daily_overview",
        return_value={
            "working_duration": "07:30:00"
        }
    ) as overview:

        result = get_working_hours(
            USER,
            "today"
        )

        overview.assert_called_once_with(
            user_id=6
        )

    assert result["data"]["working_duration"] == (
        "07:30:00"
    )


def test_monthly_working_hours():

    with patch(
        "backend.assistant_time.get_monthly_overview",
        return_value={}
    ) as overview:

        get_working_hours(
            USER,
            "this_month"
        )

        overview.assert_called_once_with(
            user_id=6
        )


def test_specific_month_working_hours():

    with patch(
        "backend.assistant_time.get_monthly_overview",
        return_value={}
    ) as overview:

        get_working_hours(
            USER,
            "specific_month",
            year=2026,
            month=11
        )

        overview.assert_called_once_with(
            user_id=6,
            year=2026,
            month=11
        )


@pytest.mark.parametrize(
    "period",
    ["invalid", "yesterday", "all_users"]
)
def test_invalid_working_period(period):

    with pytest.raises(ValueError):

        get_working_hours(
            USER,
            period
        )


# EARNINGS SECURITY


def test_daily_earnings():

    with patch(
        "backend.assistant_earnings.get_daily_earnings",
        return_value={
            "gross_earnings": "210.00"
        }
    ) as earnings:

        result = get_personal_earnings(
            USER,
            "today"
        )

        earnings.assert_called_once_with(
            user_id=6
        )

    assert result["data"]["gross_earnings"] == "210.00"


def test_monthly_earnings():

    with patch(
        "backend.assistant_earnings.get_monthly_earnings",
        return_value={}
    ) as earnings:

        get_personal_earnings(
            USER,
            "this_month"
        )

        earnings.assert_called_once_with(
            user_id=6
        )


def test_specific_month_earnings():

    with patch(
        "backend.assistant_earnings.get_monthly_earnings",
        return_value={}
    ) as earnings:

        get_personal_earnings(
            USER,
            "specific_month",
            year=2026,
            month=11
        )

        earnings.assert_called_once_with(
            user_id=6,
            year=2026,
            month=11
        )


@pytest.mark.parametrize(
    "period",
    ["invalid", "all_users", "all_salaries"]
)
def test_invalid_earnings_period(period):

    with pytest.raises(ValueError):

        get_personal_earnings(
            USER,
            period
        )


# NAVIGATION SECURITY


@pytest.mark.parametrize(
    "target",
    [
        "dashboard",
        "people",
        "organization",
        "messages",
        "inbox",
        "time",
        "documents",
        "profile"
    ]
)
def test_allowed_navigation(target):

    result = get_navigation(
        USER,
        target
    )

    assert result["action"] == "point"

    assert result["path"] == f"/{target}"

    assert result["target_id"] == f"nav-{target}"


@pytest.mark.parametrize(
    "target",
    [
        "admin",
        "hr",
        "https://example.com",
        "../admin"
    ]
)
def test_blocked_navigation(target):

    with pytest.raises(ValueError):

        get_navigation(
            USER,
            target
        )


def test_unknown_role_denied():

    unauthorized_user = {
        "id": 99,
        "role": "Unknown"
    }

    with pytest.raises(HTTPException) as error:

        get_navigation(
            unauthorized_user,
            "documents"
        )

    assert error.value.status_code == 403


# ASSISTANT SERVICE


def test_general_help():

    with patch(
        "backend.assistant_service.recognize_intent",
        return_value=AssistantIntent(
            intent="general_help"
        )
    ):

        result = ask_assistant(
            USER,
            "What can you do?"
        )

    assert result["assistant"] == "Lessie"

    assert result["intent"] == "general_help"

    assert result["result"]["type"] == "help"


def test_unsupported_request():

    with patch(
        "backend.assistant_service.recognize_intent",
        return_value=AssistantIntent(
            intent="unsupported"
        )
    ):

        result = ask_assistant(
            USER,
            "Delete another employee."
        )

    assert result["result"]["type"] == "unsupported"


def test_assistant_permission_denied():

    with patch(
        "backend.assistant_service.recognize_intent"
    ) as recognize:

        with pytest.raises(HTTPException) as error:

            ask_assistant(
                {
                    "id": 99,
                    "role": "Unknown"
                },
                "Hello"
            )

        recognize.assert_not_called()

    assert error.value.status_code == 403


def test_navigation_response():

    with patch(
        "backend.assistant_service.recognize_intent",
        return_value=AssistantIntent(
            intent="navigate",
            target="documents"
        )
    ):

        result = ask_assistant(
            USER,
            "Where are my documents?"
        )

    assert result["result"]["path"] == "/documents"

    assert result["result"]["action"] == "point"


# API SECURITY


def test_api_unauthenticated():

    with TestClient(app) as anonymous_client:

        response = anonymous_client.post(
            "/assistant/ask",
            json={
                "message": "Hello"
            }
        )

    assert response.status_code == 401


def test_api_missing_key(client, monkeypatch):

    monkeypatch.delenv(
        "GEMINI_API_KEY",
        raising=False
    )

    response = client.post(
        "/assistant/ask",
        json={
            "message": "Hello"
        }
    )

    assert response.status_code == 503


def test_api_empty_message(client):

    response = client.post(
        "/assistant/ask",
        json={
            "message": ""
        }
    )

    assert response.status_code == 422


def test_api_user_id_injection(client):

    response = client.post(
        "/assistant/ask",
        json={
            "message": "Find payslip",
            "user_id": 1
        }
    )

    assert response.status_code == 422


def test_api_success(client, ai_enabled):

    with patch(
        "backend.assistant_service.recognize_intent",
        return_value=AssistantIntent(
            intent="general_help"
        )
    ):

        response = client.post(
            "/assistant/ask",
            json={
                "message": "Hello Lessie"
            }
        )

    assert response.status_code == 200

    assert response.json()["assistant"] == "Lessie"

    assert "no-store" in response.headers["Cache-Control"]


def test_api_provider_failure(client, ai_enabled):

    with patch(
        "backend.assistant_service.recognize_intent",
        side_effect=RuntimeError(
            "Sensitive internal error"
        )
    ):

        response = client.post(
            "/assistant/ask",
            json={
                "message": "Hello"
            }
        )

    assert response.status_code == 502

    assert "Sensitive internal error" not in response.text


def test_api_invalid_ai_output(client, ai_enabled):

    with patch(
        "backend.assistant_service.recognize_intent",
        return_value=AssistantIntent(
            intent="navigate",
            target="none"
        )
    ):

        response = client.post(
            "/assistant/ask",
            json={
                "message": "Navigate"
            }
        )

    assert response.status_code == 502


def test_api_forbidden_role(client, ai_enabled):

    app.dependency_overrides[get_current_user] = (
        lambda: {
            "id": 99,
            "role": "Unknown"
        }
    )

    response = client.post(
        "/assistant/ask",
        json={
            "message": "Hello"
        }
    )

    assert response.status_code == 403