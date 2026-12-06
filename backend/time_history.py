from datetime import datetime, timezone

from backend.database import get_connection
from backend.time_calculations import (
    calculate_session_duration
)


def get_work_history(
    user_id: int,
    limit: int = 50,
    offset: int = 0
):

    if not 1 <= limit <= 100:
        raise ValueError("Invalid limit.")

    if offset < 0:
        raise ValueError("Invalid offset.")

    connection = get_connection()

    try:
        connection.execute("BEGIN")

        now = datetime.now(timezone.utc)

        total_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM work_sessions
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()[0]

        sessions = connection.execute(
            """
            SELECT *
            FROM work_sessions
            WHERE user_id = ?
            ORDER BY clock_in DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, limit, offset)
        ).fetchall()

        history = []

        for session in sessions:

            breaks = connection.execute(
                """
                SELECT *
                FROM work_breaks
                WHERE session_id = ?
                ORDER BY break_start
                """,
                (session["id"],)
            ).fetchall()

            duration = calculate_session_duration(
                session,
                breaks,
                now=now
            )

            status = "completed"

            if session["clock_out"] is None:

                status = "working"

                if any(
                    work_break["break_end"] is None
                    for work_break in breaks
                ):

                    status = "on_break"

            history.append({

                "session_id": session["id"],

                "clock_in": session["clock_in"],

                "clock_out": session["clock_out"],

                "status": status,

                "break_count": len(breaks),

                "breaks": [
                    dict(work_break)
                    for work_break in breaks
                ],

                **duration
            })

        return {

            "total_count": total_count,

            "limit": limit,

            "offset": offset,

            "has_more": (
                offset + len(history) < total_count
            ),

            "sessions": history
        }

    finally:
        connection.close()