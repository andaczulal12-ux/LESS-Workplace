from datetime import datetime, timezone

from backend.database import get_connection
from backend.ai_email_analyzer import analyze_email
from backend.ai_overrides import get_manual_overrides
from backend.inbox_access import get_accessible_email
from backend.permissions import get_permissions


def check_ai_permission(connection, user_id):

    user = connection.execute(
        """
        SELECT roles.name AS role
        FROM users
        JOIN roles ON users.role_id = roles.id
        WHERE users.id = ?
        """,
        (user_id,)
    ).fetchone()

    if user is None:
        raise PermissionError("Invalid user.")

    if "assign_email_department" not in get_permissions(
        user["role"]
    ):
        raise PermissionError(
            "AI email processing is not permitted."
        )


def process_email(
    user_id: int,
    email_id: int
) -> dict:

    connection = get_connection()

    try:

        connection.execute("BEGIN")

        check_ai_permission(connection, user_id)

        email = dict(
            get_accessible_email(
                connection,
                user_id,
                email_id
            )
        )

    finally:

        connection.close()

    analysis = analyze_email(
        subject=email["subject"],
        body=email["body"]
    )

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        check_ai_permission(connection, user_id)

        current_email = get_accessible_email(
            connection,
            user_id,
            email_id
        )

        if (
            current_email["subject"] != email["subject"]
            or current_email["body"] != email["body"]
            or current_email["ai_processed_at"]
            != email["ai_processed_at"]
        ):
            raise ValueError(
                "Email changed during AI processing."
            )

        overrides = get_manual_overrides(
            connection,
            email_id
        )

        priority = current_email["priority"]

        if not overrides["priority_overridden"]:
            priority = analysis.priority

        department_id = current_email["department_id"]

        if not overrides["department_overridden"]:

            if analysis.department == "Unassigned":

                department_id = None

            else:

                department = connection.execute(
                    """
                    SELECT id
                    FROM departments
                    WHERE name = ?
                    """,
                    (analysis.department,)
                ).fetchone()

                if department is None:
                    raise ValueError(
                        "AI selected an unknown department."
                    )

                department_id = department["id"]

        summary = " ".join(analysis.summary)

        processed_at = datetime.now(
            timezone.utc
        ).isoformat()

        connection.execute(
            """
            UPDATE customer_emails
            SET
                ai_summary = ?,
                priority = ?,
                department_id = ?,
                ai_processed_at = ?
            WHERE id = ?
            """,
            (
                summary,
                priority,
                department_id,
                processed_at,
                email_id
            )
        )

        if department_id != current_email["department_id"]:

            connection.execute(
                """
                DELETE FROM email_read_status
                WHERE email_id = ?
                """,
                (email_id,)
            )

        department_name = None

        if department_id is not None:

            department = connection.execute(
                """
                SELECT name
                FROM departments
                WHERE id = ?
                """,
                (department_id,)
            ).fetchone()

            department_name = department["name"]

        connection.commit()

        return {
            "email_id": email_id,
            "ai_summary": summary,
            "priority": priority,
            "department_id": department_id,
            "department": department_name,
            "ai_processed_at": processed_at,
            "priority_overridden": (
                overrides["priority_overridden"]
            ),
            "department_overridden": (
                overrides["department_overridden"]
            )
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()