from datetime import datetime, timezone

from backend.database import get_connection


def parse_timestamp(timestamp: str):

    parsed = datetime.fromisoformat(timestamp)

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed.astimezone(timezone.utc)


def calculate_duration(start, end):

    return max(0, (end - start).total_seconds())


def format_duration(seconds: int):

    hours, remainder = divmod(seconds, 3600)

    minutes, seconds = divmod(remainder, 60)

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def merge_intervals(intervals):

    if not intervals:
        return []

    intervals = sorted(intervals)

    merged = [intervals[0]]

    for start, end in intervals[1:]:

        previous_start, previous_end = merged[-1]

        if start <= previous_end:

            merged[-1] = (
                previous_start,
                max(previous_end, end)
            )

        else:

            merged.append((start, end))

    return merged


def calculate_session_duration(
    session,
    breaks,
    now=None,
    period_start=None,
    period_end=None
):

    if now is None:
        now = datetime.now(timezone.utc)

    start = parse_timestamp(session["clock_in"])

    end = (
        parse_timestamp(session["clock_out"])
        if session["clock_out"]
        else now
    )

    if period_start is not None:
        start = max(start, period_start)

    if period_end is not None:
        end = min(end, period_end)

    total_seconds = calculate_duration(start, end)

    break_intervals = []

    for work_break in breaks:

        break_start = parse_timestamp(
            work_break["break_start"]
        )

        break_end = (
            parse_timestamp(work_break["break_end"])
            if work_break["break_end"]
            else now
        )

        break_start = max(break_start, start)

        break_end = min(break_end, end)

        if break_end > break_start:

            break_intervals.append(
                (break_start, break_end)
            )

    merged_breaks = merge_intervals(
        break_intervals
    )

    break_seconds = sum(
        calculate_duration(start, end)
        for start, end in merged_breaks
    )

    break_seconds = min(
        break_seconds,
        total_seconds
    )

    total_seconds = int(total_seconds)

    break_seconds = int(break_seconds)

    working_seconds = total_seconds - break_seconds

    return {
        "total_seconds": total_seconds,

        "break_seconds": break_seconds,

        "working_seconds": working_seconds,

        "total_duration": format_duration(
            total_seconds
        ),

        "break_duration": format_duration(
            break_seconds
        ),

        "working_duration": format_duration(
            working_seconds
        )
    }


def get_session_duration(user_id: int, session_id: int):

    connection = get_connection()

    try:
        connection.execute("BEGIN")

        session = connection.execute(
            """
            SELECT *
            FROM work_sessions
            WHERE id = ?
              AND user_id = ?
            """,
            (session_id, user_id)
        ).fetchone()

        if session is None:

            raise LookupError(
                "Work session not found."
            )

        breaks = connection.execute(
            """
            SELECT *
            FROM work_breaks
            WHERE session_id = ?
            ORDER BY break_start
            """,
            (session_id,)
        ).fetchall()

        duration = calculate_session_duration(
            session,
            breaks
        )

        return {
            "session_id": session_id,
            **duration
        }

    finally:
        connection.close()