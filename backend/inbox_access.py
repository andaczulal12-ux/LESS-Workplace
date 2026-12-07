from backend.permissions import get_permissions


def get_inbox_user(connection, user_id: int):

    user = connection.execute(
        """
        SELECT
            users.id,
            users.department_id,
            roles.name AS role

        FROM users

        JOIN roles
            ON users.role_id = roles.id

        WHERE users.id = ?
        """,
        (user_id,)
    ).fetchone()

    if user is None:

        raise PermissionError("Invalid user.")

    return dict(user)


def get_inbox_access_filter(
    connection,
    user_id: int
):

    user = get_inbox_user(
        connection,
        user_id
    )

    permissions = get_permissions(
        user["role"]
    )

    if "view_all_customer_emails" in permissions:

        return "1 = 1", []

    if "view_department_emails" in permissions:

        return (
            "customer_emails.department_id = ?",
            [user["department_id"]]
        )

    raise PermissionError(
        "Inbox access denied."
    )


def get_accessible_email(
    connection,
    user_id: int,
    email_id: int
):

    access_filter, parameters = (
        get_inbox_access_filter(
            connection,
            user_id
        )
    )

    email = connection.execute(
        f"""
        SELECT customer_emails.*

        FROM customer_emails

        WHERE customer_emails.id = ?

        AND ({access_filter})
        """,
        [email_id, *parameters]
    ).fetchone()

    if email is None:

        raise LookupError(
            "Email not found."
        )

    return dict(email)


def check_email_priority_permission(
    connection,
    user_id: int,
    email_id: int
):

    user = get_inbox_user(
        connection,
        user_id
    )

    permissions = get_permissions(
        user["role"]
    )

    if "manage_email_priority" not in permissions:

        raise PermissionError(
            "Priority management is not permitted."
        )

    return get_accessible_email(
        connection,
        user_id,
        email_id
    )


def check_department_assignment_permission(
    connection,
    user_id: int,
    email_id: int
):

    user = get_inbox_user(
        connection,
        user_id
    )

    permissions = get_permissions(
        user["role"]
    )

    if "assign_email_department" not in permissions:

        raise PermissionError(
            "Department assignment is not permitted."
        )

    return get_accessible_email(
        connection,
        user_id,
        email_id
    )