from backend.database import get_connection


def update_profile(user_id: int, full_name: str):

    full_name = full_name.strip()

    if not 2 <= len(full_name) <= 100:
        raise ValueError(
            "Full name must contain 2 to 100 characters."
        )

    if any(ord(char) < 32 for char in full_name):
        raise ValueError("Invalid name.")

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            UPDATE users
            SET full_name = ?
            WHERE id = ?
            """,
            (full_name, user_id)
        )

        if cursor.rowcount != 1:
            raise LookupError("User not found.")

        connection.commit()

        return {
            "id": user_id,
            "full_name": full_name
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()
