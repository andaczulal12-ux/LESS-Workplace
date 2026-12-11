from backend.demo_context import workspace_database
import os
import sqlite3
from pathlib import Path


DB_PATH = Path(
    os.getenv(
        "LESS_DATABASE_PATH",
        str(Path(__file__).resolve().parent / "less.db")
    )
).resolve()


def get_connection():
    connection = sqlite3.connect(workspace_database(DB_PATH))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_database():
    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    schema_path = Path(__file__).resolve().parent / "schema.sql"

    connection = get_connection()

    try:
        connection.executescript(
            schema_path.read_text(encoding="utf-8")
        )
        connection.commit()
    finally:
        connection.close()
