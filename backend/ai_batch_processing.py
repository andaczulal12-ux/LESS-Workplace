from backend.database import get_connection

from backend.ai_email_processing import (
    process_email,
    check_ai_permission
)


MAX_BATCH_SIZE = 5


def process_pending_emails(
    user_id: int,
    limit: int = 5
) -> dict:

    if not 1 <= limit <= MAX_BATCH_SIZE:
        raise ValueError(
            "Invalid AI batch size."
        )

    connection = get_connection()

    try:

        check_ai_permission(
            connection,
            user_id
        )

        emails = connection.execute(
            """
            SELECT id
            FROM customer_emails
            WHERE ai_processed_at IS NULL
            ORDER BY received_at ASC, id ASC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

        email_ids = [
            email["id"]
            for email in emails
        ]

    finally:

        connection.close()

    results = []
    failed = []

    for email_id in email_ids:

        try:

            result = process_email(
                user_id,
                email_id
            )

            results.append(result)

        except PermissionError:

            raise

        except Exception:

            failed.append({
                "email_id": email_id,
                "error": "AI processing failed."
            })

    return {
        "requested": len(email_ids),
        "processed": len(results),
        "failed": len(failed),
        "results": results,
        "errors": failed
    }