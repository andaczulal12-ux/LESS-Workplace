from backend.database import get_connection


DOCUMENT_CATEGORIES = [

    (
        "Employment Contracts",
        "Personal employment contracts",
        "personal"
    ),

    (
        "Payslips",
        "Monthly salary statements",
        "personal"
    ),

    (
        "Certificates",
        "Personal certificates and qualifications",
        "personal"
    ),

    (
        "Tax Documents",
        "Personal tax-related documents",
        "personal"
    ),

    (
        "Personal Records",
        "Other personal employee documents",
        "personal"
    ),

    (
        "Company Policies",
        "Internal company rules and policies",
        "company"
    ),

    (
        "Employee Handbook",
        "Employee guidelines and information",
        "company"
    ),

    (
        "Internal Forms",
        "Standard company forms",
        "company"
    ),

    (
        "Training Materials",
        "Employee training resources",
        "company"
    ),

    (
        "Company Announcements",
        "Official company announcements",
        "company"
    )
]


def seed_document_categories():

    connection = get_connection()

    try:

        connection.executemany(
            """
            INSERT INTO document_categories (
                name,
                description,
                scope
            )
            VALUES (?, ?, ?)

            ON CONFLICT(name, scope)
            DO NOTHING
            """,
            DOCUMENT_CATEGORIES
        )

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def get_document_categories(
    scope: str | None = None
):

    if scope not in (
        None,
        "personal",
        "company"
    ):

        raise ValueError(
            "Invalid document scope."
        )

    connection = get_connection()

    try:

        query = """
            SELECT
                id,
                name,
                description,
                scope

            FROM document_categories
        """

        parameters = []

        if scope is not None:

            query += " WHERE scope = ?"

            parameters.append(scope)

        query += " ORDER BY scope, name"

        categories = connection.execute(
            query,
            parameters
        ).fetchall()

        return [
            dict(category)
            for category in categories
        ]

    finally:

        connection.close()


def get_document_category(category_id: int):

    connection = get_connection()

    try:

        category = connection.execute(
            """
            SELECT
                id,
                name,
                description,
                scope

            FROM document_categories

            WHERE id = ?
            """,
            (category_id,)
        ).fetchone()

        if category is None:

            raise LookupError(
                "Document category not found."
            )

        return dict(category)

    finally:

        connection.close()