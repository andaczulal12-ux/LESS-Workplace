import sqlite3

from backend.database import get_connection
from backend.security import hash_password


def get_admin_options():

    connection = get_connection()

    try:

        roles = connection.execute(
            "SELECT id, name FROM roles ORDER BY name"
        ).fetchall()

        departments = connection.execute(
            "SELECT id, name FROM departments ORDER BY name"
        ).fetchall()

        return {
            "roles": [dict(row) for row in roles],
            "departments": [
                dict(row) for row in departments
            ]
        }

    finally:

        connection.close()


def create_employee(
    full_name,
    email,
    password,
    position,
    role_id,
    department_id
):

    full_name = full_name.strip()
    email = email.strip().lower()
    position = position.strip()

    if not 2 <= len(full_name) <= 100:
        raise ValueError("Invalid employee name.")

    if not 2 <= len(position) <= 100:
        raise ValueError("Invalid position.")

    if any(ord(char) < 32 for char in full_name + position):
        raise ValueError("Invalid characters.")

    if not 12 <= len(password) <= 128 or not password.strip():
        raise ValueError("Invalid password.")

    password_hash = hash_password(password)

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        role = connection.execute(
            "SELECT name FROM roles WHERE id = ?",
            (role_id,)
        ).fetchone()

        if role is None:
            raise ValueError("Invalid role.")

        if role["name"] not in {
            "Employee", "Manager", "HR Manager"
        }:
            raise PermissionError(
                "This role cannot be assigned."
            )

        department = connection.execute(
            "SELECT id FROM departments WHERE id = ?",
            (department_id,)
        ).fetchone()

        if department is None:
            raise ValueError("Invalid department.")

        existing = connection.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing:
            raise ValueError("Email already exists.")

        cursor = connection.execute(
            """
            INSERT INTO users (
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
                full_name,
                email,
                password_hash,
                position,
                role_id,
                department_id
            )
        )

        employee_id = cursor.lastrowid

        connection.commit()

        return {
            "id": employee_id,
            "full_name": full_name,
            "email": email,
            "position": position,
            "role_id": role_id,
            "department_id": department_id,
            "message": "Employee created successfully."
        }

    except sqlite3.IntegrityError as error:

        connection.rollback()

        raise ValueError(
            "Employee could not be created."
        ) from error

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()
