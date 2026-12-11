from contextvars import ContextVar
from pathlib import Path


current_workspace = ContextVar(
    "current_workspace",
    default=None
)


def get_workspace():
    return current_workspace.get()


def set_workspace(path: Path):
    return current_workspace.set(path)


def reset_workspace(token):
    current_workspace.reset(token)


def workspace_database(default_path: Path):

    workspace = get_workspace()

    if workspace is None:
        return default_path

    return workspace / "less.db"


def workspace_storage(default_path: Path):

    workspace = get_workspace()

    if workspace is None:
        return default_path

    return workspace / "storage"
