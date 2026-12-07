from backend.database import get_connection

from backend.inbox_access import (
    check_email_priority_permission
)

from backend.inbox_search import VALID_PRIORITIES

from backend.ai_overrides import (
    set_manual_override
)


def update_email_priority(
    user_id: int,
    email_id: int,
    priority: str
):

    if priority not in VALID_PRIORITIES:
        raise ValueError("Invalid priority.")

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        email = check_email_priority_permission(
            connection,
            user_id,
            email_id
        )

        previous_priority = email["priority"]

        connection.execute(
            """
            UPDATE customer_emails
            SET priority = ?
            WHERE id = ?
            """,
            (priority, email_id)
        )

        set_manual_override(
            connection,
            email_id,
            "priority"
        )

        updated_email = connection.execute(
            """
            SELECT
                id,
                subject,
                priority,
                department_id,
                status

            FROM customer_emails
            WHERE id = ?
            """,
            (email_id,)
        ).fetchone()

        result = dict(updated_email)

        result["previous_priority"] = previous_priority

        result["changed"] = (
            previous_priority != priority
        )

        result["manual_override"] = True

        connection.commit()

        return result

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()