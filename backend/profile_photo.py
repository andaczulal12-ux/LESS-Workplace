import re
import sqlite3
import logging
from backend.storage_quota import write_with_quota
from backend.demo_context import workspace_storage, get_workspace
from backend.storage_config import STORAGE_ROOT
import io
import uuid
import warnings

from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.database import get_connection


PHOTO_STORAGE = STORAGE_ROOT / "profiles"


def get_photo_storage():
    return workspace_storage(STORAGE_ROOT) / "profiles" if get_workspace() is not None else PHOTO_STORAGE

MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_PIXELS = 20_000_000

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


def cleanup_old_photo(filename, connection):

    if not filename:
        return

    if not re.fullmatch(r"[a-f0-9]{32}\.webp", filename):
        return

    try:
        connection.execute("BEGIN IMMEDIATE")

        reference = connection.execute(
            "SELECT 1 FROM users WHERE profile_image = ? LIMIT 1",
            (filename,)
        ).fetchone()

        if reference is None:
            storage = get_photo_storage().resolve()
            path = storage / filename

            if (
                not path.is_symlink()
                and path.is_file()
                and path.resolve().parent == storage
                and path.stat().st_nlink == 1
            ):
                path.unlink()

        connection.commit()

    except (OSError, sqlite3.Error):
        connection.rollback()
        logging.getLogger(__name__).warning(
            "Old profile photo cleanup failed."
        )



def save_profile_photo(user_id: int, file):

    data = file.read(MAX_FILE_SIZE + 1)

    if not data:
        raise ValueError("Empty image file.")

    if len(data) > MAX_FILE_SIZE:
        raise ValueError("Image must not exceed 5 MB.")

    try:

        with warnings.catch_warnings():

            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning
            )

            with Image.open(io.BytesIO(data)) as image:

                if image.format not in ALLOWED_FORMATS:
                    raise ValueError(
                        "Only JPEG, PNG and WebP are allowed."
                    )

                if image.width * image.height > MAX_PIXELS:
                    raise ValueError("Image dimensions are too large.")

                image = ImageOps.exif_transpose(image)

                image = ImageOps.fit(
                    image.convert("RGB"),
                    (512, 512),
                    method=Image.Resampling.LANCZOS
                )

                output = io.BytesIO()

                image.save(
                    output,
                    format="WEBP",
                    quality=88
                )

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning
    ) as error:

        raise ValueError(
            "Invalid or unsupported image."
        ) from error

    get_photo_storage().mkdir(
        parents=True,
        exist_ok=True
    )

    filename = f"{uuid.uuid4().hex}.webp"

    destination = get_photo_storage() / filename

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        user = connection.execute(
            """
            SELECT profile_image
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if user is None:
            raise LookupError("User not found.")

        with destination.open("xb") as target:
            write_with_quota(target, output.getvalue())

        connection.execute(
            """
            UPDATE users
            SET profile_image = ?
            WHERE id = ?
            """,
            (filename, user_id)
        )

        connection.commit()

        cleanup_old_photo(user["profile_image"], connection)

        return {
            "message": "Profile photo updated.",
            "profile_image": filename
        }

    except Exception:

        connection.rollback()

        destination.unlink(missing_ok=True)

        raise

    finally:

        connection.close()


def get_profile_photo(user_id: int):

    connection = get_connection()

    try:

        user = connection.execute(
            """
            SELECT profile_image
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if user is None or not user["profile_image"]:
            raise LookupError("Profile photo not found.")

        filename = user["profile_image"]

        if Path(filename).name != filename:
            raise LookupError("Invalid photo path.")

        path = get_photo_storage() / filename

        if (
            path.is_symlink()
            or not path.is_file()
            or path.suffix != ".webp"
            or path.resolve().parent != get_photo_storage().resolve()
        ):
            raise LookupError("Profile photo not found.")

        return path

    finally:

        connection.close()
