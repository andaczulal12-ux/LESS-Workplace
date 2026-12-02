from datetime import datetime, timedelta, timezone
from backend.database import get_connection


ONLINE_TIMEOUT_MINUTES = 5


def init_presence():
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS user_presence (
                user_id INTEGER PRIMARY KEY,
                last_seen TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
                ON DELETE CASCADE
            )
        """)

        connection.commit()

    finally:
        connection.close()


def update_presence(user_id: int):
    connection = get_connection()

    try:
        current_time = datetime.now(timezone.utc).isoformat()

        connection.execute(
            """
            INSERT INTO user_presence (user_id, last_seen)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET last_seen = excluded.last_seen
            """,
            (user_id, current_time)
        )

        connection.commit()

    finally:
        connection.close()


def get_user_status(user_id: int):
    connection = get_connection()

    try:
        presence = connection.execute(
            """
            SELECT last_seen
            FROM user_presence
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()

        if presence is None:
            return {
                "status": "offline",
                "last_seen": None
            }

        last_seen = datetime.fromisoformat(
            presence["last_seen"]
        )

        current_time = datetime.now(timezone.utc)

        is_online = (
            current_time - last_seen
            < timedelta(minutes=ONLINE_TIMEOUT_MINUTES)
        )

        return {
            "status": "online" if is_online else "offline",
            "last_seen": presence["last_seen"]
        }

    finally:
        connection.close()