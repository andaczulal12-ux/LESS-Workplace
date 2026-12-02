import os

from backend.database import get_connection, init_database
from backend.security import hash_password
from backend.organization import seed_organization


def seed_database():
    demo_password = os.getenv("DEMO_USER_PASSWORD")

    if not demo_password:
        raise ValueError("DEMO_USER_PASSWORD is not set.")

    init_database()

    connection = get_connection()

    roles = [
        "CEO",
        "Manager",
        "HR Manager",
        "Employee",
        "IT Admin"
    ]

    departments = [
        "Management",
        "IT",
        "Human Resources",
        "Sales"
    ]

    employees = [
        ("Alexander Weber", "alexander", "CEO", "CEO", "Management"),
        ("Zeynep Yılmaz", "zeynep", "IT Manager", "Manager", "IT"),
        ("Priya Sharma", "priya", "HR Manager", "HR Manager", "Human Resources"),
        ("Omar Al-Hassan", "omar", "Sales Manager", "Manager", "Sales"),
        ("Min-jun Park", "minjun", "IT Administrator", "IT Admin", "IT"),
        ("Aiko Tanaka", "aiko", "Software Developer", "Employee", "IT"),
        ("Sofia Rossi", "sofia", "HR Employee", "Employee", "Human Resources"),
        ("Lucas Moreau", "lucas", "Sales Employee", "Employee", "Sales")
    ]

    try:
        connection.executemany(
            "INSERT OR IGNORE INTO roles (name) VALUES (?)",
            [(role,) for role in roles]
        )

        connection.executemany(
            "INSERT OR IGNORE INTO departments (name) VALUES (?)",
            [(department,) for department in departments]
        )

        for name, username, position, role, department in employees:

            role_id = connection.execute(
                "SELECT id FROM roles WHERE name = ?",
                (role,)
            ).fetchone()["id"]

            department_id = connection.execute(
                "SELECT id FROM departments WHERE name = ?",
                (department,)
            ).fetchone()["id"]

            connection.execute(
                """
                INSERT OR IGNORE INTO users
                (
                    full_name,
                    email,
                    password_hash,
                    position,
                    role_id,
                    department_id
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    username + "@less.example",
                    hash_password(demo_password),
                    position,
                    role_id,
                    department_id
                )
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    seed_organization()

    print("Roles created successfully!")
    print("Departments created successfully!")
    print("Employee accounts processed successfully!")
    print("Organization created successfully!")


if __name__ == "__main__":
    seed_database()