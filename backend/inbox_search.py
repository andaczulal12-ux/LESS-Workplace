from backend.database import get_connection

from backend.inbox_access import (
    get_inbox_access_filter
)


VALID_PRIORITIES = {
    "unclassified",
    "low",
    "normal",
    "high",
    "urgent"
}


VALID_STATUSES = {
    "open",
    "in_progress",
    "resolved"
}


def escape_search(value: str):

    return (
        value
        .replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )


def search_emails(
    user_id: int,
    search: str = "",
    department_id: int | None = None,
    priority: str | None = None,
    status: str | None = None,
    unread_only: bool = False,
    unassigned_only: bool = False,
    limit: int = 50,
    offset: int = 0
):

    search = search.strip()

    if len(search) > 200:

        raise ValueError(
            "Search must not exceed 200 characters."
        )

    if priority is not None:

        if priority not in VALID_PRIORITIES:

            raise ValueError("Invalid priority.")

    if status is not None:

        if status not in VALID_STATUSES:

            raise ValueError("Invalid status.")

    if not 1 <= limit <= 100:

        raise ValueError("Invalid limit.")

    if offset < 0:

        raise ValueError("Invalid offset.")

    if department_id is not None:

        if department_id <= 0:

            raise ValueError("Invalid department.")

    if unassigned_only and department_id is not None:

        raise ValueError(
            "Conflicting department filters."
        )

    connection = get_connection()

    try:

        connection.execute("BEGIN")

        access_filter, access_parameters = (
            get_inbox_access_filter(
                connection,
                user_id
            )
        )

        conditions = [
            f"({access_filter})"
        ]

        parameters = [
            user_id,
            *access_parameters
        ]

        if search:

            pattern = f"%{escape_search(search)}%"

            conditions.append(
                """
                (
                    customer_emails.sender_name
                        LIKE ? ESCAPE '\\'

                    OR customer_emails.sender_email
                        LIKE ? ESCAPE '\\'

                    OR customer_emails.subject
                        LIKE ? ESCAPE '\\'

                    OR customer_emails.body
                        LIKE ? ESCAPE '\\'
                )
                """
            )

            parameters.extend(
                [pattern] * 4
            )

        if department_id is not None:

            conditions.append(
                "customer_emails.department_id = ?"
            )

            parameters.append(department_id)

        if priority is not None:

            conditions.append(
                "customer_emails.priority = ?"
            )

            parameters.append(priority)

        if status is not None:

            conditions.append(
                "customer_emails.status = ?"
            )

            parameters.append(status)

        if unread_only:

            conditions.append(
                "email_read_status.read_at IS NULL"
            )

        if unassigned_only:

            conditions.append(
                "customer_emails.department_id IS NULL"
            )

        where_clause = " AND ".join(
            conditions
        )

        base_query = f"""
            FROM customer_emails

            LEFT JOIN departments

                ON customer_emails.department_id
                    = departments.id

            LEFT JOIN email_read_status

                ON customer_emails.id
                    = email_read_status.email_id

                AND email_read_status.user_id = ?

            WHERE {where_clause}
        """

        total_count = connection.execute(
            f"""
            SELECT COUNT(*)

            {base_query}
            """,
            parameters
        ).fetchone()[0]

        emails = connection.execute(
            f"""
            SELECT

                customer_emails.id,

                customer_emails.sender_name,

                customer_emails.sender_email,

                customer_emails.subject,

                customer_emails.department_id,

                departments.name AS department,

                customer_emails.priority,

                customer_emails.status,

                customer_emails.ai_summary,

                customer_emails.ai_processed_at,

                customer_emails.received_at,

                CASE

                    WHEN email_read_status.read_at
                        IS NULL

                    THEN 0

                    ELSE 1

                END AS is_read

            {base_query}

            ORDER BY

                customer_emails.received_at DESC,

                customer_emails.id DESC

            LIMIT ?

            OFFSET ?
            """,
            [
                *parameters,
                limit,
                offset
            ]
        ).fetchall()

        results = []

        for email in emails:

            item = dict(email)

            item["is_read"] = bool(
                item["is_read"]
            )

            results.append(item)

        return {

            "total_count": total_count,

            "limit": limit,

            "offset": offset,

            "has_more": (
                offset + len(results)
                < total_count
            ),

            "emails": results

        }

    finally:

        connection.close()