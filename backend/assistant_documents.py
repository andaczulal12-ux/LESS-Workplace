from backend.document_search import search_documents

from backend.permissions import check_permission


MAX_DOCUMENT_RESULTS = 10


def find_documents(
    current_user: dict,
    search_query: str
) -> dict:

    check_permission(
        current_user,
        "view_own_documents"
    )

    search_query = search_query.strip()

    if not search_query:
        raise ValueError(
            "Document search query is required."
        )

    if len(search_query) > 200:
        raise ValueError(
            "Document search query is too long."
        )

    search_result = search_documents(
        user_id=current_user["id"],
        search=search_query,
        limit=MAX_DOCUMENT_RESULTS,
        offset=0
    )

    documents = []

    for document in search_result["documents"]:

        documents.append({
            "id": document["id"],
            "title": document["title"],
            "description": document["description"],
            "category": document["category"],
            "scope": document["scope"],
            "filename": document["original_filename"],
            "file_size": document["file_size"],
            "created_at": document["created_at"],
            "download_url": (
                f"/documents/{document['id']}/download"
            )
        })

    return {
        "type": "document_search",
        "query": search_query,
        "total_count": search_result["total_count"],
        "returned_count": len(documents),
        "has_more": search_result["has_more"],
        "documents": documents
    }