from backend.database import get_connection


DEMO_WAGES = {
    "alexander@less.example": 6500,
    "zeynep@less.example": 4200,
    "priya@less.example": 3800,
    "omar@less.example": 3800,
    "minjun@less.example": 3000,
    "aiko@less.example": 2800,
    "sofia@less.example": 2400,
    "lucas@less.example": 2200
}


def seed_wages():

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        updated_count = 0

        for email, wage in DEMO_WAGES.items():

            cursor = connection.execute(
                """
                UPDATE users
                SET hourly_wage_cents = ?
                WHERE email = ?
                  AND hourly_wage_cents = 0
                """,
                (wage, email)
            )

            updated_count += cursor.rowcount

        connection.commit()

        print(
            f"Demo hourly wages initialized: "
            f"{updated_count} employees updated."
        )

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


if __name__ == "__main__":

    seed_wages()