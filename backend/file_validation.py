from pathlib import Path
from zipfile import ZipFile, is_zipfile


def validate_file_content(
    file_path: Path,
    extension: str
):

    with file_path.open("rb") as file:
        header = file.read(16)

    if extension == ".pdf":

        valid = header.startswith(b"%PDF-")

    elif extension == ".png":

        valid = header.startswith(
            b"\x89PNG\r\n\x1a\n"
        )

    elif extension in {".jpg", ".jpeg"}:

        valid = header.startswith(
            b"\xff\xd8\xff"
        )

    elif extension in {".docx", ".xlsx", ".pptx"}:

        if not is_zipfile(file_path):
            raise ValueError(
                "Invalid Office document."
            )

        required_files = {
            ".docx": "word/document.xml",
            ".xlsx": "xl/workbook.xml",
            ".pptx": "ppt/presentation.xml"
        }

        with ZipFile(file_path) as archive:

            names = set(archive.namelist())

            valid = (
                "[Content_Types].xml" in names
                and required_files[extension] in names
            )

    elif extension in {".txt", ".csv"}:

        try:
            content = file_path.read_bytes()
            content.decode("utf-8-sig")

            valid = b"\x00" not in content

        except UnicodeDecodeError:
            valid = False

    else:

        valid = False

    if not valid:
        raise ValueError(
            "File content does not match its extension."
        )