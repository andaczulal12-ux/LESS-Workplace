import pytest

from pypdf import PdfWriter

from pypdf.generic import (
    DictionaryObject,
    NameObject,
    TextStringObject
)

from backend.pdf_security import (
    validate_pdf_structure
)

from backend.document_upload import (
    validate_document_filename
)

from backend.seed_documents import generate_pdf

from test_documents import (
    client,
    login_as,
    upload_pdf
)


def test_valid_pdf_structure(tmp_path):

    file_path = tmp_path / "valid.pdf"

    with generate_pdf(
        "Test Document",
        "Test Employee",
        "Personal Records"
    ) as buffer:

        file_path.write_bytes(
            buffer.getvalue()
        )

    result = validate_pdf_structure(file_path)

    assert result["page_count"] == 1

    assert result["encrypted"] is False


@pytest.mark.parametrize(
    "content",
    [
        b"Not a PDF",
        b"%PDF-1.4 fake content",
        b"%PDF-1.4\nFake document\n%%EOF",
        b"",
        b"<html>Fake document</html>"
    ]
)
def test_invalid_pdf_structure(
    tmp_path,
    content
):

    file_path = tmp_path / "invalid.pdf"

    file_path.write_bytes(content)

    with pytest.raises(ValueError):

        validate_pdf_structure(file_path)


def test_encrypted_pdf_rejected(tmp_path):

    file_path = tmp_path / "encrypted.pdf"

    writer = PdfWriter()

    writer.add_blank_page(
        width=595,
        height=842
    )

    writer.encrypt("TestPassword123")

    with file_path.open("wb") as file:

        writer.write(file)

    with pytest.raises(ValueError):

        validate_pdf_structure(file_path)


def test_pdf_javascript_rejected(tmp_path):

    file_path = tmp_path / "javascript.pdf"

    writer = PdfWriter()

    writer.add_blank_page(
        width=595,
        height=842
    )

    javascript_action = DictionaryObject({
        NameObject("/Type"): NameObject("/Action"),
        NameObject("/S"): NameObject("/JavaScript"),
        NameObject("/JS"): TextStringObject(
            "app.alert('Security test');"
        )
    })

    writer.root_object[
        NameObject("/OpenAction")
    ] = javascript_action

    with file_path.open("wb") as file:

        writer.write(file)

    with pytest.raises(ValueError):

        validate_pdf_structure(file_path)


def test_pdf_embedded_file_rejected(tmp_path):

    file_path = tmp_path / "embedded.pdf"

    writer = PdfWriter()

    writer.add_blank_page(
        width=595,
        height=842
    )

    writer.add_attachment(
        "test.txt",
        b"Embedded test content"
    )

    with file_path.open("wb") as file:

        writer.write(file)

    with pytest.raises(ValueError):

        validate_pdf_structure(file_path)


def test_pdf_without_pages_rejected(tmp_path):

    file_path = tmp_path / "empty.pdf"

    writer = PdfWriter()

    with file_path.open("wb") as file:

        writer.write(file)

    with pytest.raises(ValueError):

        validate_pdf_structure(file_path)


def test_pdf_page_limit(tmp_path, monkeypatch):

    from backend import pdf_security

    monkeypatch.setattr(
        pdf_security,
        "MAX_PDF_PAGES",
        2
    )

    file_path = tmp_path / "pages.pdf"

    writer = PdfWriter()

    for _ in range(3):

        writer.add_blank_page(
            width=595,
            height=842
        )

    with file_path.open("wb") as file:

        writer.write(file)

    with pytest.raises(
        ValueError,
        match="page limit"
    ):

        validate_pdf_structure(file_path)


@pytest.mark.parametrize(
    "filename",
    [
        "contract.pdf",
        "November Payslip.pdf",
        "Arbeitsvertrag_2026.PDF",
        "Maaş Bordrosu.pdf",
        "Überstunden.pdf"
    ]
)
def test_valid_filenames(filename):

    assert (
        validate_document_filename(filename)
        == filename
    )


@pytest.mark.parametrize(
    "filename",
    [
        "../secret.pdf",
        "..\\secret.pdf",
        "folder/document.pdf",
        "folder\\document.pdf",
        "CON.pdf",
        "NUL.pdf",
        "COM1.pdf",
        "LPT1.pdf",
        ".hidden.pdf",
        "document.exe",
        "document.pdf.exe",
        "document<script>.pdf",
        "document\n.pdf",
        "document\r.pdf",
        "document\x00.pdf",
        "document\u202e.pdf",
        " document.pdf",
        "document.pdf ",
        "A" * 181 + ".pdf",
        ""
    ]
)
def test_invalid_filenames(filename):

    with pytest.raises(ValueError):

        validate_document_filename(filename)


def test_fake_pdf_rejected_by_api(client):

    headers = login_as(client, "priya")

    response = upload_pdf(
        client,
        headers,
        filename="fake.pdf",
        content=b"%PDF-1.4\nFake PDF\n%%EOF"
    )

    assert response.status_code == 400