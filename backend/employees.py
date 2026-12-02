from backend.database import get_connection


def search_employees(
    search: str = "",
    department: str = "",
    position: str = ""
):
    connection = get_connection()

    try:
        query = """
            SELECT
                users.id,
                users.full_name,
                users.email,
                users.position,
                users.profile_image,
                roles.name AS role,
                departments.name AS department
            FROM users
            JOIN roles ON users.role_id = roles.id
            JOIN departments ON users.department_id = departments.id
            WHERE 1 = 1
        """

        parameters = []

        if search.strip():
            keyword = f"%{search.strip()}%"

            query += """
                AND (
                    users.full_name LIKE ?
                    OR users.position LIKE ?
                    OR departments.name LIKE ?
                    OR users.email LIKE ?
                )
            """

            parameters.extend([
                keyword,
                keyword,
                keyword,
                keyword
            ])

        if department.strip():
            query += " AND departments.name = ? COLLATE NOCASE"
            parameters.append(department.strip())

        if position.strip():
            query += " AND users.position LIKE ?"
            parameters.append(f"%{position.strip()}%")

        query += " ORDER BY users.full_name"

        employees = connection.execute(
            query,
            parameters
        ).fetchall()

        return [dict(employee) for employee in employees]

    finally:
        connection.close()


def get_employee_profile(employee_id: int):
    connection = get_connection()

    try:
        employee = connection.execute(
            """
            SELECT
                users.id,
                users.full_name,
                users.email,
                users.position,
                users.profile_image,
                roles.name AS role,
                departments.name AS department
            FROM users
            JOIN roles ON users.role_id = roles.id
            JOIN departments ON users.department_id = departments.id
            WHERE users.id = ?
            """,
            (employee_id,)
        ).fetchone()

        if employee is None:
            return None

        return dict(employee)

    finally:
        connection.close()