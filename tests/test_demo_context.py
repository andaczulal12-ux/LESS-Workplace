from pathlib import Path

from backend.demo_context import (
    set_workspace,
    reset_workspace,
    workspace_database,
    workspace_storage
)


def test_default_database(tmp_path):
    path = tmp_path / "default.db"
    assert workspace_database(path) == path


def test_isolated_database(tmp_path):
    visitor = tmp_path / "visitor_a"
    token = set_workspace(visitor)

    try:
        assert workspace_database(
            Path("default.db")
        ) == visitor / "less.db"
    finally:
        reset_workspace(token)


def test_isolated_storage(tmp_path):
    visitor = tmp_path / "visitor_a"
    token = set_workspace(visitor)

    try:
        assert workspace_storage(
            Path("storage")
        ) == visitor / "storage"
    finally:
        reset_workspace(token)


def test_workspace_separation(tmp_path):
    visitor_a = tmp_path / "visitor_a"
    visitor_b = tmp_path / "visitor_b"

    token = set_workspace(visitor_a)
    try:
        database_a = workspace_database(Path("default.db"))
        storage_a = workspace_storage(Path("storage"))
    finally:
        reset_workspace(token)

    token = set_workspace(visitor_b)
    try:
        database_b = workspace_database(Path("default.db"))
        storage_b = workspace_storage(Path("storage"))
    finally:
        reset_workspace(token)

    assert database_a != database_b
    assert storage_a != storage_b


def test_context_reset(tmp_path):
    default = tmp_path / "default.db"
    token = set_workspace(tmp_path / "visitor")

    reset_workspace(token)

    assert workspace_database(default) == default
