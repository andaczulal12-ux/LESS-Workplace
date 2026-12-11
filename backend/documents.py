from backend.demo_context import workspace_storage, get_workspace
from backend.storage_config import STORAGE_ROOT
from pathlib import Path

from backend.database import get_connection


DOCUMENT_STORAGE_PATH = STORAGE_ROOT / "documents"


def get_document_storage():
    return workspace_storage(STORAGE_ROOT) / "documents" if get_workspace() is not None else DOCUMENT_STORAGE_PATH


MAX_DOCUMENT_SIZE = 10 * 1024 * 1024


def init_documents():

    connection = get_connection()

    try:

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS document_categories (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL,

                description TEXT,

                scope TEXT NOT NULL
                    CHECK (
                        scope IN ('personal', 'company')
                    ),

                UNIQUE (name, scope),

                UNIQUE (id, scope)

            );


            CREATE TABLE IF NOT EXISTS documents (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                title TEXT NOT NULL
                    CHECK (
                        length(trim(title)) BETWEEN 1 AND 200
                    ),

                description TEXT,

                category_id INTEGER NOT NULL,

                scope TEXT NOT NULL
                    CHECK (
                        scope IN ('personal', 'company')
                    ),

                owner_id INTEGER,

                uploaded_by INTEGER NOT NULL,

                original_filename TEXT NOT NULL,

                stored_filename TEXT NOT NULL UNIQUE,

                content_type TEXT NOT NULL
                    DEFAULT 'application/pdf'
                    CHECK (
                        content_type = 'application/pdf'
                    ),

                file_size INTEGER NOT NULL
                    CHECK (
                        file_size > 0
                        AND file_size <= 10485760
                    ),

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (category_id, scope)
                    REFERENCES document_categories(id, scope),

                FOREIGN KEY (owner_id)
                    REFERENCES users(id),

                FOREIGN KEY (uploaded_by)
                    REFERENCES users(id),

                CHECK (

                    (
                        scope = 'personal'
                        AND owner_id IS NOT NULL
                    )

                    OR

                    (
                        scope = 'company'
                        AND owner_id IS NULL
                    )

                )

            );


            CREATE INDEX IF NOT EXISTS idx_documents_owner
            ON documents(owner_id);


            CREATE INDEX IF NOT EXISTS idx_documents_scope
            ON documents(scope);


            CREATE INDEX IF NOT EXISTS idx_documents_category
            ON documents(category_id);


            CREATE INDEX IF NOT EXISTS idx_documents_created
            ON documents(created_at);

            """
        )

        connection.commit()

    finally:

        connection.close()
