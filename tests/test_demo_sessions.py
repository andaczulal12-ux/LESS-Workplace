import pytest

from backend.demo_sessions import (
    create_session_id,
    is_valid_session_id,
    get_session_path
)


def test_session_id_length():
    assert len(create_session_id()) == 64


def test_unique_sessions():
    sessions = {
        create_session_id()
        for _ in range(100)
    }

    assert len(sessions) == 100


def test_valid_session():
    assert is_valid_session_id(create_session_id())


@pytest.mark.parametrize("value", [
    "",
    "../",
    "../../backend",
    "invalid",
    "a" * 65,
    "g" * 64,
    None
])
def test_invalid_session(value):
    assert not is_valid_session_id(value)


def test_workspace_path():
    session_id = create_session_id()
    assert get_session_path(session_id).name == session_id


def test_path_traversal():
    with pytest.raises(ValueError):
        get_session_path("../../backend")
