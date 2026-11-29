import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "less.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_database():
    schema_path = Path(__file__).resolve().parent / "schema.sql"

    connection = get_connection()

    try:
        connection.executescript(
            schema_path.read_text(encoding="utf-8")
        )
        connection.commit()
    finally:
        connection.close()