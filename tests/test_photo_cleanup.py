import sqlite3
import uuid

import pytest

from backend import profile_photo


@pytest.fixture
def photo_environment(tmp_path, monkeypatch):

    monkeypatch.setattr(
        profile_photo,
        "get_photo_storage",
        lambda: tmp_path
    )

    connection = sqlite3.connect(":memory:")

    connection.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            profile_image TEXT
        )
        """
    )

    connection.commit()

    yield tmp_path, connection

    connection.close()


def test_unused_photo_removed(photo_environment):

    storage, connection = photo_environment

    filename = f"{uuid.uuid4().hex}.webp"
    photo = storage / filename
    photo.write_bytes(b"old photo")

    profile_photo.cleanup_old_photo(filename, connection)

    assert not photo.exists()


def test_referenced_photo_preserved(photo_environment):

    storage, connection = photo_environment

    filename = f"{uuid.uuid4().hex}.webp"
    photo = storage / filename
    photo.write_bytes(b"profile photo")

    connection.execute(
        "INSERT INTO users VALUES (?, ?)",
        (1, filename)
    )
    connection.commit()

    profile_photo.cleanup_old_photo(filename, connection)

    assert photo.exists()


def test_invalid_filename_preserved(photo_environment):

    storage, connection = photo_environment

    photo = storage / "important.webp"
    photo.write_bytes(b"important")

    profile_photo.cleanup_old_photo(
        "important.webp", connection
    )

    assert photo.exists()


def test_missing_photo_is_safe(photo_environment):

    storage, connection = photo_environment

    profile_photo.cleanup_old_photo(
        f"{uuid.uuid4().hex}.webp",
        connection
    )


def test_empty_photo_is_safe(photo_environment):

    storage, connection = photo_environment

    profile_photo.cleanup_old_photo(None, connection)


def test_path_traversal_rejected(photo_environment):

    storage, connection = photo_environment

    profile_photo.cleanup_old_photo(
        "../important.webp",
        connection
    )
