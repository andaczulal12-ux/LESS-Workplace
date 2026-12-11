from backend.database import get_connection


def migrate_token_version():

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        columns = connection.execute(
            "PRAGMA table_info(users)"
        ).fetchall()

        column_names = {
            column["name"]
            for column in columns
        }

        if "token_version" not in column_names:

            connection.execute(
                """
                ALTER TABLE users
                ADD COLUMN token_version
                INTEGER NOT NULL DEFAULT 1
                """
            )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


if __name__ == "__main__":

    migrate_token_version()

    print("Token version migration successful.")
