from backend.database import get_connection

from backend.inbox_access import (
    get_accessible_email
)


def get_email_detail(
    user_id: int,
    email_id: int
):

    connection = get_connection()

    try:

        connection.execute("BEGIN")

        email = get_accessible_email(
            connection,
            user_id,
            email_id
        )

        department = connection.execute(
            """
            SELECT name

            FROM departments

            WHERE id = ?
            """,
            (email["department_id"],)
        ).fetchone()

        read_status = connection.execute(
            """
            SELECT read_at

            FROM email_read_status

            WHERE email_id = ?

            AND user_id = ?
            """,
            (
                email_id,
                user_id
            )
        ).fetchone()

        email["department"] = (
            department["name"]
            if department is not None
            else None
        )

        email["is_read"] = (
            read_status is not None
        )

        email["read_at"] = (
            read_status["read_at"]
            if read_status is not None
            else None
        )

        return email

    finally:

        connection.close()


def mark_email_as_read(
    user_id: int,
    email_id: int
):

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        get_accessible_email(
            connection,
            user_id,
            email_id
        )

        connection.execute(
            """
            INSERT INTO email_read_status (

                email_id,

                user_id

            )

            VALUES (?, ?)

            ON CONFLICT(email_id, user_id)

            DO NOTHING
            """,
            (
                email_id,
                user_id
            )
        )

        read_status = connection.execute(
            """
            SELECT read_at

            FROM email_read_status

            WHERE email_id = ?

            AND user_id = ?
            """,
            (
                email_id,
                user_id
            )
        ).fetchone()

        connection.commit()

        return {

            "email_id": email_id,

            "is_read": True,

            "read_at": read_status["read_at"]

        }

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def mark_email_as_unread(
    user_id: int,
    email_id: int
):

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        get_accessible_email(
            connection,
            user_id,
            email_id
        )

        connection.execute(
            """
            DELETE FROM email_read_status

            WHERE email_id = ?

            AND user_id = ?
            """,
            (
                email_id,
                user_id
            )
        )

        connection.commit()

        return {

            "email_id": email_id,

            "is_read": False,

            "read_at": None

        }

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()