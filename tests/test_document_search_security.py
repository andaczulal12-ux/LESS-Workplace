import pytest

from test_documents import (
    client,
    login_as,
    upload_pdf
)


def search_documents(client, headers, search):

    response = client.get(
        "/documents",
        headers=headers,
        params={
            "search": search
        }
    )

    assert response.status_code == 200

    return response.json()


@pytest.mark.parametrize(
    "search",
    [
        "' OR 1=1 --",
        "'; DROP TABLE documents; --",
        "' UNION SELECT * FROM users --",
        '" OR "1"="1',
        "' OR 'a'='a"
    ]
)
def test_sql_injection_is_rejected(
    client,
    search
):

    headers = login_as(client, "aiko")

    result = search_documents(
        client,
        headers,
        search
    )

    assert result["total_count"] == 0

    normal_result = search_documents(
        client,
        headers,
        ""
    )

    assert normal_result["total_count"] == 8


def test_percent_character_is_literal(client):

    hr = login_as(client, "priya")

    response = upload_pdf(
        client,
        hr,
        title="Bonus 10% Agreement",
        filename="bonus.pdf"
    )

    assert response.status_code == 201

    document_id = response.json()["id"]

    aiko = login_as(client, "aiko")

    result = search_documents(
        client,
        aiko,
        "%"
    )

    assert result["total_count"] == 1

    assert result["documents"][0]["id"] == document_id


def test_underscore_character_is_literal(client):

    hr = login_as(client, "priya")

    response = upload_pdf(
        client,
        hr,
        title="Plain Document",
        filename="plain.pdf"
    )

    assert response.status_code == 201

    plain_document_id = response.json()["id"]

    aiko = login_as(client, "aiko")

    all_documents = search_documents(
        client,
        aiko,
        ""
    )

    assert all_documents["total_count"] == 9

    result = search_documents(
        client,
        aiko,
        "_"
    )

    result_ids = {
        document["id"]
        for document in result["documents"]
    }

    assert result["total_count"] == 8

    assert plain_document_id not in result_ids


def test_backslash_character_is_literal(client):

    hr = login_as(client, "priya")

    response = upload_pdf(
        client,
        hr,
        title="Reference A\\B",
        filename="reference.pdf"
    )

    assert response.status_code == 201

    document_id = response.json()["id"]

    aiko = login_as(client, "aiko")

    result = search_documents(
        client,
        aiko,
        "\\"
    )

    assert result["total_count"] == 1

    assert result["documents"][0]["id"] == document_id


def test_combined_wildcard_characters(client):

    hr = login_as(client, "priya")

    response = upload_pdf(
        client,
        hr,
        title="Reference %_2026",
        filename="reference.pdf"
    )

    assert response.status_code == 201

    document_id = response.json()["id"]

    aiko = login_as(client, "aiko")

    result = search_documents(
        client,
        aiko,
        "%_"
    )

    assert result["total_count"] == 1

    assert result["documents"][0]["id"] == document_id


def test_search_cannot_expose_private_documents(client):

    hr = login_as(client, "priya")

    response = upload_pdf(
        client,
        hr,
        owner_id=8,
        title="Confidential Bonus 50%",
        filename="confidential.pdf"
    )

    assert response.status_code == 201

    aiko = login_as(client, "aiko")

    result = search_documents(
        client,
        aiko,
        "50%"
    )

    assert result["total_count"] == 0

    lucas = login_as(client, "lucas")

    authorized_result = search_documents(
        client,
        lucas,
        "50%"
    )

    assert authorized_result["total_count"] == 1


def test_search_with_whitespace(client):

    headers = login_as(client, "aiko")

    result = search_documents(
        client,
        headers,
        "   employment   "
    )

    assert result["total_count"] == 1


def test_case_insensitive_search(client):

    headers = login_as(client, "aiko")

    lowercase = search_documents(
        client,
        headers,
        "employment"
    )

    uppercase = search_documents(
        client,
        headers,
        "EMPLOYMENT"
    )

    assert lowercase == uppercase

    assert lowercase["total_count"] == 1


def test_empty_search_returns_accessible_documents(client):

    headers = login_as(client, "aiko")

    result = search_documents(
        client,
        headers,
        ""
    )

    assert result["total_count"] == 8


def test_whitespace_only_search(client):

    headers = login_as(client, "aiko")

    result = search_documents(
        client,
        headers,
        "     "
    )

    assert result["total_count"] == 8


def test_search_length_limit(client):

    headers = login_as(client, "aiko")

    response = client.get(
        "/documents",
        headers=headers,
        params={
            "search": "A" * 201
        }
    )

    assert response.status_code == 422


def test_search_length_boundary(client):

    headers = login_as(client, "aiko")

    response = client.get(
        "/documents",
        headers=headers,
        params={
            "search": "A" * 200
        }
    )

    assert response.status_code == 200

    assert response.json()["total_count"] == 0


def test_search_pagination_respects_access_control(client):

    headers = login_as(client, "aiko")

    response = client.get(
        "/documents",
        headers=headers,
        params={
            "search": "",
            "scope": "personal",
            "limit": 1,
            "offset": 3
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_count"] == 3

    assert result["documents"] == []

    assert result["has_more"] is False