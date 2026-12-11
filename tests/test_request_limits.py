import asyncio
from concurrent.futures import ThreadPoolExecutor


def run_async_test(coroutine):
    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(
            asyncio.run, coroutine
        ).result()


import pytest

from backend.request_limits import (
    RequestSizeLimitMiddleware,
    DOCUMENT_REQUEST_LIMIT,
    MESSAGE_REQUEST_LIMIT,
    DEFAULT_REQUEST_LIMIT
)

from test_documents import client


def test_document_request_limit(client):

    response = client.post(
        "/documents/upload",
        content=b"A" * (DOCUMENT_REQUEST_LIMIT + 1)
    )

    assert response.status_code == 413


def test_message_request_limit(client):

    response = client.post(
        "/messages/send-file",
        content=b"A" * (MESSAGE_REQUEST_LIMIT + 1)
    )

    assert response.status_code == 413


def test_default_request_limit(client):

    response = client.post(
        "/auth/login",
        content=b"A" * (DEFAULT_REQUEST_LIMIT + 1)
    )

    assert response.status_code == 413


def test_normal_login_request(client):

    response = client.post(
        "/auth/login",
        json={
            "email": "aiko@less.example",
            "password": "DocumentTest2026!"
        }
    )

    assert response.status_code == 200


async def simulate_request(headers, chunks):

    messages = []

    app_called = False

    received_body = bytearray()

    async def dummy_app(scope, receive, send):

        nonlocal app_called

        app_called = True

        while True:

            message = await receive()

            received_body.extend(
                message.get("body", b"")
            )

            if not message.get("more_body", False):

                break

        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": []
        })

        await send({
            "type": "http.response.body",
            "body": b"OK"
        })

    middleware = RequestSizeLimitMiddleware(
        dummy_app
    )

    incoming = iter(chunks)

    async def receive():

        return next(incoming)

    async def send(message):

        messages.append(message)

    scope = {
        "type": "http",
        "path": "/auth/login",
        "method": "POST",
        "headers": headers
    }

    await middleware(
        scope,
        receive,
        send
    )

    return (
        messages,
        app_called,
        bytes(received_body)
    )


def test_oversized_request_without_content_length():

    messages, app_called, _ = run_async_test(
        simulate_request(
            [],
            [
                {
                    "type": "http.request",
                    "body": b"A" * DEFAULT_REQUEST_LIMIT,
                    "more_body": True
                },
                {
                    "type": "http.request",
                    "body": b"B",
                    "more_body": False
                }
            ]
        )
    )

    assert messages[0]["status"] == 413

    assert app_called is False


def test_valid_chunked_request():

    messages, app_called, body = run_async_test(
        simulate_request(
            [],
            [
                {
                    "type": "http.request",
                    "body": b"Hello ",
                    "more_body": True
                },
                {
                    "type": "http.request",
                    "body": b"LESS",
                    "more_body": False
                }
            ]
        )
    )

    assert messages[0]["status"] == 200

    assert app_called is True

    assert body == b"Hello LESS"


@pytest.mark.parametrize(
    "headers",
    [
        [(b"content-length", b"-1")],
        [(b"content-length", b"invalid")],
        [
            (b"content-length", b"10"),
            (b"content-length", b"20")
        ]
    ]
)
def test_invalid_content_length(headers):

    messages, app_called, _ = run_async_test(
        simulate_request(
            headers,
            []
        )
    )

    assert messages[0]["status"] == 400

    assert app_called is False


def test_exact_request_size_boundary():

    messages, app_called, body = run_async_test(
        simulate_request(
            [],
            [
                {
                    "type": "http.request",
                    "body": b"A" * DEFAULT_REQUEST_LIMIT,
                    "more_body": False
                }
            ]
        )
    )

    assert messages[0]["status"] == 200

    assert app_called is True

    assert len(body) == DEFAULT_REQUEST_LIMIT
