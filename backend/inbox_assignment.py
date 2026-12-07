from backend.database import get_connection

from backend.inbox_access import (
    check_department_assignment_permission
)

from backend.ai_overrides import (
    set_manual_override
)


def assign_email_department(
    user_id: int,
    email_id: int,
    department_id: int | None
):

    if department_id is not None:

        if department_id <= 0:
            raise ValueError(
                "Invalid department ID."
            )

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        email = check_department_assignment_permission(
            connection,
            user_id,
            email_id
        )

        previous_department_id = email["department_id"]

        department_name = None

        if department_id is not None:

            department = connection.execute(
                """
                SELECT id, name
                FROM departments
                WHERE id = ?
                """,
                (department_id,)
            ).fetchone()

            if department is None:
                raise LookupError(
                    "Department not found."
                )

            department_name = department["name"]

        changed = (
            previous_department_id != department_id
        )

        if changed:

            connection.execute(
                """
                UPDATE customer_emails
                SET department_id = ?
                WHERE id = ?
                """,
                (department_id, email_id)
            )

            connection.execute(
                """
                DELETE FROM email_read_status
                WHERE email_id = ?
                """,
                (email_id,)
            )

        set_manual_override(
            connection,
            email_id,
            "department"
        )

        connection.commit()

        return {
            "email_id": email_id,
            "previous_department_id": previous_department_id,
            "department_id": department_id,
            "department": department_name,
            "changed": changed,
            "manual_override": True
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()