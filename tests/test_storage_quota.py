import pytest

from fastapi import HTTPException
from backend import storage_quota
from backend.demo_context import set_workspace, reset_workspace


@pytest.fixture
def workspace(tmp_path, monkeypatch):

    monkeypatch.setenv("LESS_DEMO_MODE", "true")

    monkeypatch.setattr(
        storage_quota,
        "MAX_STORAGE_BYTES",
        100
    )

    (tmp_path / "storage").mkdir()

    token = set_workspace(tmp_path)

    try:
        yield tmp_path
    finally:
        reset_workspace(token)


def test_empty_storage(workspace):
    assert storage_quota.get_storage_usage() == 0


def test_allowed_upload(workspace):
    storage_quota.check_storage_quota(50)


def test_excessive_upload(workspace):

    with pytest.raises(HTTPException) as error:
        storage_quota.check_storage_quota(101)

    assert error.value.status_code == 413


def test_existing_storage(workspace):

    path = workspace / "storage" / "test.txt"
    path.write_bytes(b"x" * 80)

    assert storage_quota.get_storage_usage() == 80

    with pytest.raises(HTTPException):
        storage_quota.check_storage_quota(21)


def test_write_with_quota(workspace):

    path = workspace / "storage" / "test.txt"

    with path.open("wb") as file:

        storage_quota.write_with_quota(
            file, b"x" * 80
        )

        with pytest.raises(HTTPException):
            storage_quota.write_with_quota(
                file, b"x" * 21
            )

    assert path.stat().st_size == 80


def test_local_mode(monkeypatch):

    monkeypatch.setenv("LESS_DEMO_MODE", "false")

    storage_quota.check_storage_quota(999999999)
