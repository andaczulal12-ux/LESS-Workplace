import pytest

from backend import security
from backend.demo_sessions import create_session_id


@pytest.fixture(autouse=True)
def configure_secret(monkeypatch):
    monkeypatch.setattr(
        security,
        "SECRET_KEY",
        "test-secret-key-for-workspace-binding-only"
    )


def test_workspace_token():
    workspace = create_session_id()

    token = security.create_access_token(
        1,
        1,
        workspace_id=workspace
    )

    payload = security.decode_access_token(token)

    assert payload["workspace"] == workspace
    assert payload["sub"] == "1"


def test_local_token():
    token = security.create_access_token(1, 1)
    payload = security.decode_access_token(token)

    assert "workspace" not in payload


def test_separate_workspace_tokens():
    first = create_session_id()
    second = create_session_id()

    token_a = security.create_access_token(
        1, 1, workspace_id=first
    )

    token_b = security.create_access_token(
        1, 1, workspace_id=second
    )

    assert security.decode_access_token(
        token_a
    )["workspace"] != security.decode_access_token(
        token_b
    )["workspace"]
