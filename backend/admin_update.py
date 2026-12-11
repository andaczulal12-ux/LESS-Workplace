from backend.database import get_connection


ASSIGNABLE_ROLES = {
    "Employee",
    "Manager",
    "HR Manager"
}


def update_employee(
    employee_id,
    admin_id,
    position,
    role_id,
    department_id
):

    position = position.strip()

    if not 2 <= len(position) <= 100:
        raise ValueError("Invalid position.")

    if any(ord(char) < 32 for char in position):
        raise ValueError("Invalid characters.")

    if employee_id == admin_id:
        raise PermissionError(
            "You cannot modify your own account."
        )

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        employee = connection.execute(
            """
            SELECT
                users.id,
                users.role_id,
                users.department_id,
                roles.name AS role
            FROM users
            JOIN roles ON users.role_id = roles.id
            WHERE users.id = ?
            """,
            (employee_id,)
        ).fetchone()

        if employee is None:
            raise LookupError("Employee not found.")

        if employee["role"] not in ASSIGNABLE_ROLES:
            raise PermissionError(
                "This account is protected."
            )

        role = connection.execute(
            "SELECT name FROM roles WHERE id = ?",
            (role_id,)
        ).fetchone()

        if role is None:
            raise ValueError("Invalid role.")

        if role["name"] not in ASSIGNABLE_ROLES:
            raise PermissionError(
                "This role cannot be assigned."
            )

        department = connection.execute(
            """
            SELECT name
            FROM departments
            WHERE id = ?
            """,
            (department_id,)
        ).fetchone()

        if department is None:
            raise ValueError("Invalid department.")

        permissions_changed = (
            employee["role_id"] != role_id
            or employee["department_id"] != department_id
        )

        connection.execute(
            """
            UPDATE users
            SET
                position = ?,
                role_id = ?,
                department_id = ?,
                token_version = token_version + ?
            WHERE id = ?
            """,
            (
                position,
                role_id,
                department_id,
                int(permissions_changed),
                employee_id
            )
        )

        connection.commit()

        return {
            "id": employee_id,
            "position": position,
            "role": role["name"],
            "department": department["name"],
            "sessions_invalidated": permissions_changed,
            "message": "Employee updated successfully."
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()
