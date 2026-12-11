from starlette.responses import JSONResponse


MIB = 1024 * 1024

DOCUMENT_REQUEST_LIMIT = 11 * MIB

MESSAGE_REQUEST_LIMIT = 11 * MIB

DEFAULT_REQUEST_LIMIT = 1 * MIB


class RequestSizeLimitMiddleware:

    def __init__(self, app):

        self.app = app

    def get_request_limit(self, path):

        path = path.rstrip("/")

        if path == "/documents/upload":

            return DOCUMENT_REQUEST_LIMIT

        if path == "/messages/send-file":

            return MESSAGE_REQUEST_LIMIT

        if path == "/profile/photo":
            return 6 * MIB

        return DEFAULT_REQUEST_LIMIT

    async def reject_request(
        self,
        scope,
        receive,
        send,
        status_code,
        detail
    ):

        response = JSONResponse(

            status_code=status_code,

            content={
                "detail": detail
            }
        )

        await response(
            scope,
            receive,
            send
        )

    async def __call__(
        self,
        scope,
        receive,
        send
    ):

        if scope["type"] != "http":

            await self.app(
                scope,
                receive,
                send
            )

            return

        limit = self.get_request_limit(
            scope["path"]
        )

        headers = scope.get("headers", [])

        content_lengths = [

            value

            for name, value in headers

            if name.lower() == b"content-length"
        ]

        if len(content_lengths) > 1:

            await self.reject_request(

                scope,
                receive,
                send,
                400,
                "Invalid Content-Length header."
            )

            return

        if content_lengths:

            try:

                content_length = int(
                    content_lengths[0]
                )

                if content_length < 0:

                    raise ValueError()

            except ValueError:

                await self.reject_request(

                    scope,
                    receive,
                    send,
                    400,
                    "Invalid Content-Length header."
                )

                return

            if content_length > limit:

                await self.reject_request(

                    scope,
                    receive,
                    send,
                    413,
                    "Request body is too large."
                )

                return

        body = bytearray()

        while True:

            message = await receive()

            if message["type"] == "http.disconnect":

                return

            if message["type"] != "http.request":

                continue

            chunk = message.get("body", b"")

            if len(body) + len(chunk) > limit:

                await self.reject_request(

                    scope,
                    receive,
                    send,
                    413,
                    "Request body is too large."
                )

                return

            body.extend(chunk)

            if not message.get("more_body", False):

                break

        request_body = bytes(body)

        del body

        delivered = False

        async def limited_receive():

            nonlocal delivered

            if not delivered:

                delivered = True

                return {

                    "type": "http.request",

                    "body": request_body,

                    "more_body": False
                }

            return await receive()

        await self.app(

            scope,

            limited_receive,

            send
        )
