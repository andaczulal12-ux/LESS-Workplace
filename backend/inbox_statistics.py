from backend.database import get_connection

from backend.inbox_access import (
    get_inbox_access_filter
)


def get_inbox_statistics(user_id: int):

    connection = get_connection()

    try:

        connection.execute("BEGIN")

        access_filter, parameters = (
            get_inbox_access_filter(
                connection,
                user_id
            )
        )

        statistics = connection.execute(
            f"""
            SELECT

                COUNT(*) AS total_emails,

                COUNT(
                    CASE WHEN email_read_status.read_at
                    IS NULL THEN 1 END
                ) AS unread_emails,

                COUNT(
                    CASE WHEN customer_emails.priority
                    = 'urgent' THEN 1 END
                ) AS urgent_emails,

                COUNT(
                    CASE WHEN customer_emails.priority
                    = 'high' THEN 1 END
                ) AS high_priority_emails,

                COUNT(
                    CASE WHEN customer_emails.status
                    = 'open' THEN 1 END
                ) AS open_emails,

                COUNT(
                    CASE WHEN customer_emails.status
                    = 'in_progress' THEN 1 END
                ) AS in_progress_emails,

                COUNT(
                    CASE WHEN customer_emails.status
                    = 'resolved' THEN 1 END
                ) AS resolved_emails,

                COUNT(
                    CASE WHEN customer_emails.department_id
                    IS NULL THEN 1 END
                ) AS unassigned_emails,

                COUNT(
                    CASE WHEN customer_emails.ai_processed_at
                    IS NOT NULL THEN 1 END
                ) AS ai_processed_emails

            FROM customer_emails

            LEFT JOIN email_read_status

                ON customer_emails.id
                    = email_read_status.email_id

                AND email_read_status.user_id = ?

            WHERE ({access_filter})
            """,
            [user_id, *parameters]
        ).fetchone()

        departments = connection.execute(
            f"""
            SELECT

                customer_emails.department_id,

                COALESCE(
                    departments.name,
                    'Unassigned'
                ) AS department,

                COUNT(*) AS email_count

            FROM customer_emails

            LEFT JOIN departments

                ON customer_emails.department_id
                    = departments.id

            WHERE ({access_filter})

            GROUP BY
                customer_emails.department_id,
                departments.name

            ORDER BY department
            """,
            parameters
        ).fetchall()

        result = dict(statistics)

        result["read_emails"] = (
            result["total_emails"]
            - result["unread_emails"]
        )

        result["departments"] = [
            dict(department)
            for department in departments
        ]

        return result

    finally:

        connection.close()