import os
import time

from uuid import uuid4

from backend import database, documents

from backend.document_cleanup import (
    cleanup_orphan_files,
    MINIMUM_FILE_AGE
)

from test_documents import client


def create_orphan_file(old=True):

    storage_path = documents.DOCUMENT_STORAGE_PATH

    storage_path.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = storage_path / f"{uuid4().hex}.pdf"

    file_path.write_bytes(
        b"%PDF-1.4 test document"
    )

    if old:

        old_time = (
            time.time()
            - MINIMUM_FILE_AGE
            - 3600
        )

        os.utime(
            file_path,
            (old_time, old_time)
        )

    return file_path


def test_dry_run_detects_orphan_file(client):

    orphan = create_orphan_file()

    result = cleanup_orphan_files()

    assert orphan.name in result["orphan_files"]

    assert orphan.exists()

    assert result["deleted_files"] == []


def test_cleanup_deletes_old_orphan_file(client):

    orphan = create_orphan_file()

    result = cleanup_orphan_files(
        dry_run=False
    )

    assert orphan.name in result["deleted_files"]

    assert not orphan.exists()


def test_recent_orphan_file_is_preserved(client):

    orphan = create_orphan_file(
        old=False
    )

    result = cleanup_orphan_files(
        dry_run=False
    )

    assert orphan.exists()

    assert orphan.name in result["skipped_files"]


def test_registered_documents_are_preserved(client):

    storage_path = documents.DOCUMENT_STORAGE_PATH

    files_before = {
        file.name
        for file in storage_path.iterdir()
        if file.is_file()
    }

    old_time = (
        time.time()
        - MINIMUM_FILE_AGE
        - 3600
    )

    for filename in files_before:

        os.utime(
            storage_path / filename,
            (old_time, old_time)
        )

    result = cleanup_orphan_files(
        dry_run=False
    )

    files_after = {
        file.name
        for file in storage_path.iterdir()
        if file.is_file()
    }

    assert files_before == files_after

    assert result["deleted_files"] == []


def test_unmanaged_files_are_preserved(client):

    file_path = (
        documents.DOCUMENT_STORAGE_PATH
        / "important_notes.txt"
    )

    file_path.write_text(
        "Important information",
        encoding="utf-8"
    )

    old_time = (
        time.time()
        - MINIMUM_FILE_AGE
        - 3600
    )

    os.utime(
        file_path,
        (old_time, old_time)
    )

    result = cleanup_orphan_files(
        dry_run=False
    )

    assert file_path.exists()

    assert file_path.name in result["skipped_files"]


def test_missing_document_is_detected(client):

    connection = database.get_connection()

    try:

        document = connection.execute(
            """
            SELECT id, stored_filename
            FROM documents
            LIMIT 1
            """
        ).fetchone()

    finally:

        connection.close()

    file_path = (
        documents.DOCUMENT_STORAGE_PATH
        / document["stored_filename"]
    )

    file_path.unlink()

    result = cleanup_orphan_files()

    assert (
        document["stored_filename"]
        in result["missing_files"]
    )


def test_cleanup_is_idempotent(client):

    orphan = create_orphan_file()

    first = cleanup_orphan_files(
        dry_run=False
    )

    second = cleanup_orphan_files(
        dry_run=False
    )

    assert orphan.name in first["deleted_files"]

    assert second["deleted_files"] == []


def test_cleanup_preserves_database_records(client):

    create_orphan_file()

    cleanup_orphan_files(
        dry_run=False
    )

    connection = database.get_connection()

    try:

        count = connection.execute(
            "SELECT COUNT(*) FROM documents"
        ).fetchone()[0]

        assert count == 29

    finally:

        connection.close()