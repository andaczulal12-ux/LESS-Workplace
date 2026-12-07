from backend.database import get_connection


def init_ai_overrides():

    connection = get_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS email_ai_overrides (
                email_id INTEGER PRIMARY KEY,

                priority_overridden INTEGER NOT NULL
                    DEFAULT 0
                    CHECK (priority_overridden IN (0, 1)),

                department_overridden INTEGER NOT NULL
                    DEFAULT 0
                    CHECK (department_overridden IN (0, 1)),

                updated_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (email_id)
                    REFERENCES customer_emails(id)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


def set_manual_override(
    connection,
    email_id: int,
    field: str
):

    allowed_fields = {
        "priority": "priority_overridden",
        "department": "department_overridden"
    }

    if field not in allowed_fields:
        raise ValueError(
            "Invalid override field."
        )

    column = allowed_fields[field]

    connection.execute(
        f"""
        INSERT INTO email_ai_overrides (
            email_id,
            {column}
        )
        VALUES (?, 1)

        ON CONFLICT(email_id)
        DO UPDATE SET
            {column} = 1,
            updated_at = CURRENT_TIMESTAMP
        """,
        (email_id,)
    )


def get_manual_overrides(
    connection,
    email_id: int
) -> dict:

    row = connection.execute(
        """
        SELECT
            priority_overridden,
            department_overridden

        FROM email_ai_overrides
        WHERE email_id = ?
        """,
        (email_id,)
    ).fetchone()

    if row is None:

        return {
            "priority_overridden": False,
            "department_overridden": False
        }

    return {
        "priority_overridden": bool(
            row["priority_overridden"]
        ),
        "department_overridden": bool(
            row["department_overridden"]
        )
    }