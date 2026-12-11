import argparse
import time

from uuid import UUID

from backend.database import get_connection

from backend import documents


MINIMUM_FILE_AGE = 24 * 60 * 60


def is_managed_document(filename):

    if not filename.endswith(".pdf"):

        return False

    try:

        return UUID(filename[:-4]).hex == filename[:-4]

    except ValueError:

        return False


def get_registered_files(connection):

    rows = connection.execute(
        """
        SELECT stored_filename
        FROM documents
        """
    ).fetchall()

    return {
        row["stored_filename"]
        for row in rows
    }


def cleanup_orphan_files(dry_run=True):

    storage_path = documents.get_document_storage()

    result = {

        "dry_run": dry_run,

        "orphan_files": [],

        "deleted_files": [],

        "missing_files": [],

        "skipped_files": [],

        "errors": []
    }

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        registered_files = get_registered_files(
            connection
        )

        current_time = time.time()

        if storage_path.exists():

            for file_path in storage_path.iterdir():

                filename = file_path.name

                if file_path.is_symlink():

                    result["skipped_files"].append(
                        filename
                    )

                    continue

                if not file_path.is_file():

                    continue

                if not is_managed_document(filename):

                    result["skipped_files"].append(
                        filename
                    )

                    continue

                if filename in registered_files:

                    continue

                try:

                    file_stat = file_path.stat()

                    if file_stat.st_nlink > 1:

                        result["skipped_files"].append(
                            filename
                        )

                        continue

                    file_age = (
                        current_time - file_stat.st_mtime
                    )

                    if file_age < MINIMUM_FILE_AGE:

                        result["skipped_files"].append(
                            filename
                        )

                        continue

                    result["orphan_files"].append(
                        filename
                    )

                    if not dry_run:

                        file_path.unlink()

                        result["deleted_files"].append(
                            filename
                        )

                except OSError:

                    result["errors"].append(
                        filename
                    )

        for filename in registered_files:

            if not is_managed_document(filename):

                result["missing_files"].append(
                    filename
                )

                continue

            file_path = storage_path / filename

            if (
                file_path.is_symlink()
                or not file_path.is_file()
            ):

                result["missing_files"].append(
                    filename
                )

        connection.commit()

        return result

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def main():

    parser = argparse.ArgumentParser(
        description="LESS document storage maintenance"
    )

    parser.add_argument(
        "--delete",
        action="store_true",
        help="Delete detected orphan files"
    )

    args = parser.parse_args()

    result = cleanup_orphan_files(
        dry_run=not args.delete
    )

    print("\nLESS Document Storage Maintenance")

    print("-" * 40)

    print(
        f"Dry run: {result['dry_run']}"
    )

    print(
        f"Orphan files: {len(result['orphan_files'])}"
    )

    print(
        f"Deleted files: {len(result['deleted_files'])}"
    )

    print(
        f"Missing files: {len(result['missing_files'])}"
    )

    print(
        f"Skipped files: {len(result['skipped_files'])}"
    )

    print(
        f"Errors: {len(result['errors'])}"
    )

    if result["dry_run"]:

        print("\nNo files were deleted.")


if __name__ == "__main__":

    main()
