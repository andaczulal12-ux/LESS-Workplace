from backend.demo_activity import begin_request, end_request, request_lock
import time
import jwt

from starlette.responses import JSONResponse

from backend.demo_security import is_demo_mode
from backend.security import decode_access_token
from backend.demo_sessions import (
    get_session_path,
    SESSION_LIFETIME
)
from backend.demo_context import (
    set_workspace,
    reset_workspace
)


class DemoWorkspaceMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http" or not is_demo_mode():
            await self.app(scope, receive, send)
            return

        path = scope["path"]

        if path in {"/", "/auth/login", "/app"} or path.startswith("/app/"):
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        authorization = headers.get(
            b"authorization", b""
        ).decode("latin-1")

        try:

            scheme, token = authorization.split(" ", 1)

            if scheme.lower() != "bearer":
                raise ValueError()

            payload = decode_access_token(token)

            workspace = get_session_path(
                payload.get("workspace")
            )

            if not (workspace / "less.db").is_file():
                raise ValueError()

            created_at = float((workspace / "created_at.txt").read_text(encoding="utf-8"))
            age = time.time() - created_at

            if age >= SESSION_LIFETIME:
                raise ValueError()

        except (
            jwt.InvalidTokenError,
            ValueError,
            TypeError,
            OSError
        ):

            response = JSONResponse(
                {"detail": "Invalid or expired demo session."},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"}
            )

            await response(scope, receive, send)
            return

        with request_lock:
            available = (workspace / "less.db").is_file()
            if available:
                begin_request(workspace.name)

        if not available:
            response = JSONResponse(
                {"detail": "Demo session expired."},
                status_code=401
            )
            await response(scope, receive, send)
            return

        context_token = set_workspace(workspace)

        try:
            await self.app(scope, receive, send)
        finally:
            reset_workspace(context_token)
            end_request(workspace.name)
