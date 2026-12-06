from datetime import datetime, timezone

from backend.database import get_connection


def current_timestamp():

    return datetime.now(timezone.utc).isoformat(
        timespec="microseconds"
    )


def validate_timestamp(timestamp, previous_timestamp):

    current = datetime.fromisoformat(timestamp)

    previous = datetime.fromisoformat(previous_timestamp)

    if current < previous:

        raise ValueError(
            "System clock conflict. Please try again."
        )

    return timestamp


def init_time_tracking():

    connection = get_connection()

    try:
        connection.executescript("""

            CREATE TABLE IF NOT EXISTS work_sessions (

                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                clock_in TEXT NOT NULL,
                clock_out TEXT,

                FOREIGN KEY (user_id)
                    REFERENCES users(id),

                CHECK (
                    clock_out IS NULL
                    OR clock_out >= clock_in
                )
            );

            CREATE TABLE IF NOT EXISTS work_breaks (

                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                break_start TEXT NOT NULL,
                break_end TEXT,

                FOREIGN KEY (session_id)
                    REFERENCES work_sessions(id)
                    ON DELETE CASCADE,

                CHECK (
                    break_end IS NULL
                    OR break_end >= break_start
                )
            );

            CREATE UNIQUE INDEX IF NOT EXISTS
                idx_active_work_session
            ON work_sessions(user_id)
            WHERE clock_out IS NULL;

            CREATE UNIQUE INDEX IF NOT EXISTS
                idx_active_work_break
            ON work_breaks(session_id)
            WHERE break_end IS NULL;

            CREATE INDEX IF NOT EXISTS
                idx_work_sessions_user
            ON work_sessions(user_id, clock_in);

            CREATE INDEX IF NOT EXISTS
                idx_work_breaks_session
            ON work_breaks(session_id);

        """)

        connection.commit()

    finally:
        connection.close()


def find_active_session(connection, user_id: int):

    return connection.execute(
        """
        SELECT *
        FROM work_sessions
        WHERE user_id = ?
          AND clock_out IS NULL
        """,
        (user_id,)
    ).fetchone()


def find_active_break(connection, session_id: int):

    return connection.execute(
        """
        SELECT *
        FROM work_breaks
        WHERE session_id = ?
          AND break_end IS NULL
        """,
        (session_id,)
    ).fetchone()


def get_latest_session_event(connection, session):

    latest = datetime.fromisoformat(
        session["clock_in"]
    )

    breaks = connection.execute(
        """
        SELECT break_start, break_end
        FROM work_breaks
        WHERE session_id = ?
        """,
        (session["id"],)
    ).fetchall()

    for work_break in breaks:

        for field in ("break_start", "break_end"):

            if work_break[field] is not None:

                timestamp = datetime.fromisoformat(
                    work_break[field]
                )

                latest = max(latest, timestamp)

    return latest.isoformat()


def get_active_session(user_id: int):

    connection = get_connection()

    try:
        session = find_active_session(
            connection,
            user_id
        )

        return dict(session) if session else None

    finally:
        connection.close()


def clock_in(user_id: int):

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        if find_active_session(connection, user_id):

            raise ValueError(
                "You are already clocked in."
            )

        timestamp = current_timestamp()

        previous_sessions = connection.execute(
            """
            SELECT clock_out
            FROM work_sessions
            WHERE user_id = ?
              AND clock_out IS NOT NULL
            """,
            (user_id,)
        ).fetchall()

        if previous_sessions:

            latest_end = max(
                datetime.fromisoformat(
                    row["clock_out"]
                )
                for row in previous_sessions
            )

            validate_timestamp(
                timestamp,
                latest_end.isoformat()
            )

        cursor = connection.execute(
            """
            INSERT INTO work_sessions (
                user_id,
                clock_in
            )
            VALUES (?, ?)
            """,
            (user_id, timestamp)
        )

        session = connection.execute(
            """
            SELECT *
            FROM work_sessions
            WHERE id = ?
            """,
            (cursor.lastrowid,)
        ).fetchone()

        connection.commit()

        return dict(session)

    except Exception:

        connection.rollback()
        raise

    finally:
        connection.close()


def clock_out(user_id: int):

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        session = find_active_session(
            connection,
            user_id
        )

        if session is None:

            raise ValueError(
                "You are not clocked in."
            )

        timestamp = validate_timestamp(
            current_timestamp(),
            get_latest_session_event(
                connection,
                session
            )
        )

        connection.execute(
            """
            UPDATE work_breaks
            SET break_end = ?
            WHERE session_id = ?
              AND break_end IS NULL
            """,
            (timestamp, session["id"])
        )

        connection.execute(
            """
            UPDATE work_sessions
            SET clock_out = ?
            WHERE id = ?
            """,
            (timestamp, session["id"])
        )

        result = connection.execute(
            """
            SELECT *
            FROM work_sessions
            WHERE id = ?
            """,
            (session["id"],)
        ).fetchone()

        connection.commit()

        return dict(result)

    except Exception:

        connection.rollback()
        raise

    finally:
        connection.close()


def start_break(user_id: int):

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        session = find_active_session(
            connection,
            user_id
        )

        if session is None:

            raise ValueError(
                "You must clock in before starting a break."
            )

        if find_active_break(
            connection,
            session["id"]
        ):

            raise ValueError(
                "You are already on a break."
            )

        timestamp = validate_timestamp(
            current_timestamp(),
            get_latest_session_event(
                connection,
                session
            )
        )

        cursor = connection.execute(
            """
            INSERT INTO work_breaks (
                session_id,
                break_start
            )
            VALUES (?, ?)
            """,
            (session["id"], timestamp)
        )

        work_break = connection.execute(
            """
            SELECT *
            FROM work_breaks
            WHERE id = ?
            """,
            (cursor.lastrowid,)
        ).fetchone()

        connection.commit()

        return dict(work_break)

    except Exception:

        connection.rollback()
        raise

    finally:
        connection.close()


def end_break(user_id: int):

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        session = find_active_session(
            connection,
            user_id
        )

        if session is None:

            raise ValueError(
                "You are not clocked in."
            )

        active_break = find_active_break(
            connection,
            session["id"]
        )

        if active_break is None:

            raise ValueError(
                "You are not on a break."
            )

        timestamp = validate_timestamp(
            current_timestamp(),
            get_latest_session_event(
                connection,
                session
            )
        )

        connection.execute(
            """
            UPDATE work_breaks
            SET break_end = ?
            WHERE id = ?
            """,
            (timestamp, active_break["id"])
        )

        work_break = connection.execute(
            """
            SELECT *
            FROM work_breaks
            WHERE id = ?
            """,
            (active_break["id"],)
        ).fetchone()

        connection.commit()

        return dict(work_break)

    except Exception:

        connection.rollback()
        raise

    finally:
        connection.close()


def get_work_status(user_id: int):

    connection = get_connection()

    try:
        connection.execute("BEGIN")

        session = find_active_session(
            connection,
            user_id
        )

        if session is None:

            return {
                "status": "not_working",
                "session": None,
                "active_break": None
            }

        active_break = find_active_break(
            connection,
            session["id"]
        )

        return {

            "status": (
                "on_break"
                if active_break
                else "working"
            ),

            "session": dict(session),

            "active_break": (
                dict(active_break)
                if active_break
                else None
            )
        }

    finally:
        connection.close()