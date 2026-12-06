from backend.database import get_connection


def escape_search(value: str):

    return (
        value
        .replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )


def search_documents(
    user_id: int,
    search: str = "",
    scope: str | None = None,
    category_id: int | None = None,
    limit: int = 50,
    offset: int = 0
):

    if scope not in (
        None,
        "personal",
        "company"
    ):

        raise ValueError(
            "Invalid document scope."
        )

    if not 1 <= limit <= 100:

        raise ValueError(
            "Invalid limit."
        )

    if offset < 0:

        raise ValueError(
            "Invalid offset."
        )

    search = search.strip()

    if len(search) > 200:

        raise ValueError(
            "Search query is too long."
        )

    connection = get_connection()

    try:

        connection.execute("BEGIN")

        conditions = [
            """
            (
                documents.scope = 'company'

                OR

                (
                    documents.scope = 'personal'
                    AND documents.owner_id = ?
                )
            )
            """
        ]

        parameters = [user_id]

        if scope is not None:

            conditions.append(
                "documents.scope = ?"
            )

            parameters.append(scope)

        if category_id is not None:

            conditions.append(
                "documents.category_id = ?"
            )

            parameters.append(category_id)

        if search:

            search_pattern = (
                f"%{escape_search(search)}%"
            )

            conditions.append(
                """
                (
                    documents.title
                        LIKE ? ESCAPE '\\'

                    OR documents.description
                        LIKE ? ESCAPE '\\'

                    OR documents.original_filename
                        LIKE ? ESCAPE '\\'

                    OR document_categories.name
                        LIKE ? ESCAPE '\\'
                )
                """
            )

            parameters.extend([
                search_pattern,
                search_pattern,
                search_pattern,
                search_pattern
            ])

        where_clause = " AND ".join(
            conditions
        )

        base_query = f"""
            FROM documents

            JOIN document_categories
                ON documents.category_id =
                   document_categories.id

            WHERE {where_clause}
        """

        total_count = connection.execute(
            f"""
            SELECT COUNT(*)

            {base_query}
            """,
            parameters
        ).fetchone()[0]

        documents = connection.execute(
            f"""
            SELECT

                documents.id,

                documents.title,

                documents.description,

                documents.scope,

                documents.category_id,

                document_categories.name
                    AS category,

                documents.original_filename,

                documents.content_type,

                documents.file_size,

                documents.created_at

            {base_query}

            ORDER BY
                documents.created_at DESC,
                documents.id DESC

            LIMIT ? OFFSET ?
            """,
            [
                *parameters,
                limit,
                offset
            ]
        ).fetchall()

        results = [
            dict(document)
            for document in documents
        ]

        return {

            "total_count": total_count,

            "limit": limit,

            "offset": offset,

            "has_more": (
                offset + len(results)
                < total_count
            ),

            "documents": results
        }

    finally:

        connection.close()