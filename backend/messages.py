from backend.database import get_connection


def init_messages():

    connection = get_connection()

    try:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                sender_id INTEGER NOT NULL,
                receiver_id INTEGER NOT NULL,

                content TEXT NOT NULL
                    CHECK (
                        length(trim(content)) BETWEEN 1 AND 5000
                    ),

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                read_at TEXT,

                FOREIGN KEY (sender_id)
                    REFERENCES users(id),

                FOREIGN KEY (receiver_id)
                    REFERENCES users(id),

                CHECK (sender_id != receiver_id)
            );

            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages (
                sender_id,
                receiver_id,
                created_at
            );

            CREATE INDEX IF NOT EXISTS idx_messages_pagination
            ON messages (
                sender_id,
                receiver_id,
                id
            );

            CREATE INDEX IF NOT EXISTS idx_messages_unread
            ON messages (
                receiver_id,
                read_at
            );
        """)

        connection.commit()

    finally:
        connection.close()


def validate_message_content(content: str):

    content = content.strip()

    if not content:
        raise ValueError("Message cannot be empty.")

    if len(content) > 5000:
        raise ValueError("Message is too long.")

    if "\x00" in content:
        raise ValueError(
            "Message contains invalid characters."
        )

    return content


def send_message(
    sender_id: int,
    receiver_id: int,
    content: str
):

    content = validate_message_content(content)

    if sender_id == receiver_id:
        raise ValueError("You cannot message yourself.")

    connection = get_connection()

    try:
        receiver = connection.execute(
            "SELECT id FROM users WHERE id = ?",
            (receiver_id,)
        ).fetchone()

        if receiver is None:
            raise LookupError("Receiver not found.")

        cursor = connection.execute(
            """
            INSERT INTO messages (
                sender_id,
                receiver_id,
                content
            )
            VALUES (?, ?, ?)
            """,
            (sender_id, receiver_id, content)
        )

        message_id = cursor.lastrowid

        message = connection.execute(
            "SELECT * FROM messages WHERE id = ?",
            (message_id,)
        ).fetchone()

        connection.commit()

        return dict(message)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_conversation(
    user_id: int,
    other_user_id: int,
    limit: int = 50,
    before_id: int | None = None
):

    if user_id == other_user_id:
        raise ValueError("Invalid conversation.")

    if not 1 <= limit <= 100:
        raise ValueError("Invalid message limit.")

    connection = get_connection()

    try:
        other_user = connection.execute(
            "SELECT id FROM users WHERE id = ?",
            (other_user_id,)
        ).fetchone()

        if other_user is None:
            raise LookupError("Employee not found.")

        query = """
            SELECT
                messages.*,
                users.full_name AS sender_name
            FROM messages
            JOIN users
                ON messages.sender_id = users.id
            WHERE (
                (sender_id = ? AND receiver_id = ?)
                OR
                (sender_id = ? AND receiver_id = ?)
            )
        """

        parameters = [
            user_id,
            other_user_id,
            other_user_id,
            user_id
        ]

        if before_id is not None:

            query += " AND messages.id < ?"
            parameters.append(before_id)

        query += " ORDER BY messages.id DESC LIMIT ?"

        parameters.append(limit)

        messages = connection.execute(
            query,
            parameters
        ).fetchall()

        return [
            dict(message)
            for message in reversed(messages)
        ]

    finally:
        connection.close()


def get_conversations(user_id: int):

    connection = get_connection()

    try:
        conversations = connection.execute(
            """
            WITH user_messages AS (
                SELECT
                    messages.*,
                    CASE
                        WHEN sender_id = ?
                        THEN receiver_id
                        ELSE sender_id
                    END AS other_user_id
                FROM messages
                WHERE sender_id = ?
                   OR receiver_id = ?
            ),

            conversation_summary AS (
                SELECT
                    other_user_id,
                    MAX(id) AS last_message_id,

                    SUM(
                        CASE
                            WHEN receiver_id = ?
                            AND read_at IS NULL
                            THEN 1
                            ELSE 0
                        END
                    ) AS unread_count

                FROM user_messages
                GROUP BY other_user_id
            )

            SELECT
                users.id AS employee_id,
                users.full_name,
                users.position,
                users.profile_image,

                messages.id AS last_message_id,
                messages.content AS last_message,
                messages.sender_id AS last_sender_id,
                messages.created_at AS last_message_at,

                conversation_summary.unread_count

            FROM conversation_summary

            JOIN users
                ON users.id =
                    conversation_summary.other_user_id

            JOIN messages
                ON messages.id =
                    conversation_summary.last_message_id

            ORDER BY messages.id DESC
            """,
            (user_id, user_id, user_id, user_id)
        ).fetchall()

        return [
            dict(conversation)
            for conversation in conversations
        ]

    finally:
        connection.close()


def mark_messages_as_read(
    user_id: int,
    other_user_id: int,
    up_to_id: int
):

    if user_id == other_user_id:
        raise ValueError("Invalid conversation.")

    if up_to_id <= 0:
        raise ValueError("Invalid message ID.")

    connection = get_connection()

    try:
        other_user = connection.execute(
            "SELECT id FROM users WHERE id = ?",
            (other_user_id,)
        ).fetchone()

        if other_user is None:
            raise LookupError("Employee not found.")

        cursor = connection.execute(
            """
            UPDATE messages
            SET read_at = CURRENT_TIMESTAMP
            WHERE receiver_id = ?
              AND sender_id = ?
              AND id <= ?
              AND read_at IS NULL
            """,
            (user_id, other_user_id, up_to_id)
        )

        updated_count = cursor.rowcount

        connection.commit()

        return {
            "marked_as_read": updated_count
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_unread_count(user_id: int):

    connection = get_connection()

    try:
        result = connection.execute(
            """
            SELECT COUNT(*) AS unread_count
            FROM messages
            WHERE receiver_id = ?
              AND read_at IS NULL
            """,
            (user_id,)
        ).fetchone()

        return {
            "unread_count": result["unread_count"]
        }

    finally:
        connection.close()