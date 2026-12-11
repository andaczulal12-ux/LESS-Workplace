from backend.database import get_connection
from backend.security import hash_password, verify_password


def validate_new_password(password: str):

    if not 12 <= len(password) <= 128:
        raise ValueError(
            "Password must contain 12 to 128 characters."
        )

    if not password.strip():
        raise ValueError("Invalid password.")


def change_password(
    user_id: int,
    current_password: str,
    new_password: str
):

    validate_new_password(new_password)

    connection = get_connection()

    try:

        user = connection.execute(
            """
            SELECT password_hash
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if user is None:
            raise LookupError("User not found.")

        old_hash = user["password_hash"]

        if not verify_password(
            current_password,
            old_hash
        ):
            raise ValueError(
                "Current password is incorrect."
            )

        if verify_password(
            new_password,
            old_hash
        ):
            raise ValueError(
                "New password must be different."
            )

        new_hash = hash_password(new_password)

        cursor = connection.execute(
            """
            UPDATE users
            SET password_hash = ?,
                token_version = token_version + 1
            WHERE id = ?
            AND password_hash = ?
            """,
            (new_hash, user_id, old_hash)
        )

        if cursor.rowcount != 1:
            raise ValueError(
                "Password changed concurrently. Try again."
            )

        connection.commit()

        return {
            "message": "Password updated successfully."
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()
