from backend.database import get_connection


def init_organization():
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS organization (
                employee_id INTEGER PRIMARY KEY,
                manager_id INTEGER,
                FOREIGN KEY (employee_id) REFERENCES users(id),
                FOREIGN KEY (manager_id) REFERENCES users(id),
                CHECK (employee_id != manager_id)
            )
        """)

        connection.commit()

    finally:
        connection.close()


def seed_organization():
    init_organization()

    relationships = [
        ("alexander", None),
        ("zeynep", "alexander"),
        ("priya", "alexander"),
        ("omar", "alexander"),
        ("minjun", "zeynep"),
        ("aiko", "zeynep"),
        ("sofia", "priya"),
        ("lucas", "omar")
    ]

    connection = get_connection()

    try:
        users = connection.execute(
            "SELECT id, email FROM users"
        ).fetchall()

        user_ids = {
            user["email"]: user["id"]
            for user in users
        }

        for employee, manager in relationships:
            employee_email = employee + "@less.example"
            employee_id = user_ids.get(employee_email)

            if employee_id is None:
                raise ValueError(
                    f"Employee not found: {employee_email}"
                )

            manager_id = None

            if manager:
                manager_email = manager + "@less.example"
                manager_id = user_ids.get(manager_email)

                if manager_id is None:
                    raise ValueError(
                        f"Manager not found: {manager_email}"
                    )

            connection.execute(
                """
                INSERT OR IGNORE INTO organization
                (employee_id, manager_id)
                VALUES (?, ?)
                """,
                (employee_id, manager_id)
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_organization_chart():
    connection = get_connection()

    try:
        employees = connection.execute(
            """
            SELECT
                users.id,
                users.full_name,
                users.position,
                users.profile_image,
                departments.name AS department,
                organization.manager_id
            FROM users
            JOIN departments
                ON users.department_id = departments.id
            LEFT JOIN organization
                ON users.id = organization.employee_id
            ORDER BY users.id
            """
        ).fetchall()

        return [dict(employee) for employee in employees]

    finally:
        connection.close()