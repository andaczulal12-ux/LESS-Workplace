import os

from uuid import uuid4

import pytest

from backend import documents

from backend.document_download import (
    resolve_document_path
)


@pytest.fixture
def storage(tmp_path, monkeypatch):

    storage_path = tmp_path / "documents"

    storage_path.mkdir()

    monkeypatch.setattr(
        documents,
        "DOCUMENT_STORAGE_PATH",
        storage_path
    )

    return storage_path


def test_valid_document_path(storage):

    filename = f"{uuid4().hex}.pdf"

    file_path = storage / filename

    file_path.write_bytes(b"%PDF-1.4")

    result = resolve_document_path(filename)

    assert result == file_path.resolve()


@pytest.mark.parametrize(
    "filename",
    [
        "../secret.pdf",
        "../../secret.pdf",
        "../../../secret.pdf",
        "..\\secret.pdf",
        "..\\..\\secret.pdf",
        "/etc/passwd",
        "C:\\Windows\\secret.pdf",
        "folder/document.pdf",
        "folder\\document.pdf",
        "document.pdf",
        ".hidden.pdf",
        "document.exe",
        "",
        ".",
        ".."
    ]
)
def test_invalid_document_paths(
    storage,
    filename
):

    with pytest.raises(LookupError):

        resolve_document_path(filename)


def test_missing_document_file(storage):

    filename = f"{uuid4().hex}.pdf"

    with pytest.raises(LookupError):

        resolve_document_path(filename)


def test_invalid_uuid_filename(storage):

    filename = "invalid-document.pdf"

    file_path = storage / filename

    file_path.write_bytes(b"%PDF-1.4")

    with pytest.raises(LookupError):

        resolve_document_path(filename)


def test_directory_instead_of_file(storage):

    filename = f"{uuid4().hex}.pdf"

    directory = storage / filename

    directory.mkdir()

    with pytest.raises(LookupError):

        resolve_document_path(filename)


def test_absolute_document_path(storage):

    filename = f"{uuid4().hex}.pdf"

    file_path = storage / filename

    file_path.write_bytes(b"%PDF-1.4")

    with pytest.raises(LookupError):

        resolve_document_path(str(file_path))


def test_wrong_file_extension(storage):

    filename = f"{uuid4().hex}.txt"

    file_path = storage / filename

    file_path.write_bytes(b"Secret data")

    with pytest.raises(LookupError):

        resolve_document_path(filename)


def test_symbolic_link_outside_storage(
    storage,
    tmp_path
):

    secret_file = tmp_path / "secret.pdf"

    secret_file.write_bytes(
        b"%PDF-1.4 confidential"
    )

    filename = f"{uuid4().hex}.pdf"

    symbolic_link = storage / filename

    try:

        symbolic_link.symlink_to(secret_file)

    except (OSError, NotImplementedError):

        pytest.skip(
            "Symbolic links are unavailable."
        )

    with pytest.raises(LookupError):

        resolve_document_path(filename)


def test_symbolic_link_inside_storage(storage):

    original_filename = f"{uuid4().hex}.pdf"

    original_file = storage / original_filename

    original_file.write_bytes(
        b"%PDF-1.4 confidential"
    )

    alias_filename = f"{uuid4().hex}.pdf"

    symbolic_link = storage / alias_filename

    try:

        symbolic_link.symlink_to(original_file)

    except (OSError, NotImplementedError):

        pytest.skip(
            "Symbolic links are unavailable."
        )

    with pytest.raises(LookupError):

        resolve_document_path(alias_filename)


def test_hard_link_rejected(storage):

    original_filename = f"{uuid4().hex}.pdf"

    original_file = storage / original_filename

    original_file.write_bytes(
        b"%PDF-1.4 confidential"
    )

    alias_filename = f"{uuid4().hex}.pdf"

    alias_file = storage / alias_filename

    try:

        os.link(
            original_file,
            alias_file
        )

    except (OSError, NotImplementedError):

        pytest.skip(
            "Hard links are unavailable."
        )

    with pytest.raises(LookupError):

        resolve_document_path(alias_filename)