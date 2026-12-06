from pathlib import Path

from pypdf import PdfReader


MAX_PDF_PAGES = 500

MAX_PDF_OBJECTS = 50000

BLOCKED_KEYS = {
    "/JavaScript",
    "/JS",
    "/OpenAction",
    "/AA",
    "/EmbeddedFiles",
    "/EmbeddedFile",
    "/Launch",
    "/RichMedia",
    "/XFA"
}

BLOCKED_ACTIONS = {
    "/JavaScript",
    "/Launch",
    "/SubmitForm",
    "/ImportData",
    "/GoToR"
}


def validate_pdf_structure(file_path: Path):

    try:

        with file_path.open("rb") as file:

            header = file.read(8)

            if not header.startswith(b"%PDF-"):

                raise ValueError(
                    "Invalid PDF header."
                )

            file.seek(0, 2)

            file_size = file.tell()

            file.seek(
                max(0, file_size - 2048)
            )

            ending = file.read()

            if not ending.rstrip().endswith(b"%%EOF"):

                raise ValueError(
                    "Invalid PDF ending."
                )

            file.seek(0)

            reader = PdfReader(
                file,
                strict=True
            )

            if reader.is_encrypted:

                raise ValueError(
                    "Encrypted PDFs are not allowed."
                )

            validate_pdf_objects(reader)

            page_count = len(reader.pages)

            if page_count == 0:

                raise ValueError(
                    "PDF must contain at least one page."
                )

            if page_count > MAX_PDF_PAGES:

                raise ValueError(
                    "PDF exceeds the page limit."
                )

            return {
                "page_count": page_count,
                "encrypted": False
            }

    except ValueError:

        raise

    except Exception as error:

        raise ValueError(
            "Invalid or unsupported PDF document."
        ) from error


def validate_pdf_objects(reader):

    from pypdf.generic import (
        DictionaryObject,
        ArrayObject,
        IndirectObject,
        NameObject
    )

    pending = [reader.trailer]

    visited = set()

    processed_objects = 0

    while pending:

        current = pending.pop()

        processed_objects += 1

        if processed_objects > MAX_PDF_OBJECTS:

            raise ValueError(
                "PDF structure is too complex."
            )

        if isinstance(current, IndirectObject):

            reference = (
                current.idnum,
                current.generation
            )

            if reference in visited:

                continue

            visited.add(reference)

            pending.append(
                current.get_object()
            )

        elif isinstance(current, DictionaryObject):

            for key, value in current.items():

                if str(key) in BLOCKED_KEYS:

                    raise ValueError(
                        "PDF contains unsupported active content."
                    )

                if (
                    str(key) == "/S"
                    and isinstance(value, NameObject)
                    and str(value) in BLOCKED_ACTIONS
                ):

                    raise ValueError(
                        "PDF contains a prohibited action."
                    )

                pending.append(value)

        elif isinstance(current, ArrayObject):

            pending.extend(current)