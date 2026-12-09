from contextlib import asynccontextmanager

import jwt

from fastapi import FastAPI, HTTPException, Depends

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from pydantic import BaseModel

from backend.database import (
    get_connection,
    init_database
)

from backend.security import (
    verify_password,
    create_access_token,
    decode_access_token
)

from backend.permissions import (
    get_permissions,
    check_permission
)

from backend.employees import (
    search_employees,
    get_employee_profile
)

from backend.organization import (
    init_organization,
    get_organization_chart
)

from backend.presence import (
    init_presence,
    update_presence,
    get_user_status
)

from backend.messages import init_messages

from backend.attachments import init_attachments

from backend.message_routes import create_message_router

from backend.time_tracking import init_time_tracking

from backend.time_routes import create_time_router

from backend.earnings_routes import create_earnings_router

from backend.documents import init_documents

from backend.document_categories import (
    seed_document_categories
)

from backend.document_routes import create_document_router

from backend.request_limits import RequestSizeLimitMiddleware

from backend.inbox import init_inbox

from backend.inbox_routes import create_inbox_router

from backend.ai_overrides import init_ai_overrides

from backend.ai_routes import create_ai_router

from backend.assistant_routes import create_assistant_router


@asynccontextmanager
async def lifespan(app: FastAPI):

    init_database()

    init_organization()

    init_presence()

    init_messages()

    init_attachments()

    init_time_tracking()

    init_documents()

    seed_document_categories()

    init_inbox()

    init_ai_overrides()

    yield


app = FastAPI(
    title="LESS Workplace",
    lifespan=lifespan
)


app.add_middleware(
    RequestSizeLimitMiddleware
)


bearer_scheme = HTTPBearer(
    auto_error=False
)


class LoginRequest(BaseModel):

    email: str

    password: str


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    )
):

    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or missing access token",
        headers={
            "WWW-Authenticate": "Bearer"
        }
    )

    if credentials is None:

        raise unauthorized

    try:

        payload = decode_access_token(
            credentials.credentials
        )

        user_id = int(
            payload["sub"]
        )

    except (
        jwt.InvalidTokenError,
        ValueError,
        KeyError,
        TypeError
    ):

        raise unauthorized

    connection = get_connection()

    try:

        user = connection.execute(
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

            JOIN roles
                ON users.role_id = roles.id

            JOIN departments
                ON users.department_id = departments.id

            WHERE users.id = ?
            """,
            (user_id,)
        ).fetchone()

        if user is None:

            raise unauthorized

        return dict(user)

    finally:

        connection.close()


def require_permission(permission: str):

    def permission_checker(
        current_user: dict = Depends(
            get_current_user
        )
    ):

        check_permission(
            current_user,
            permission
        )

        return current_user

    return permission_checker


app.include_router(
    create_message_router(require_permission)
)

app.include_router(
    create_time_router(require_permission)
)

app.include_router(
    create_earnings_router(require_permission)
)

app.include_router(
    create_document_router(require_permission)
)

app.include_router(
    create_inbox_router(require_permission)
)

app.include_router(
    create_ai_router(require_permission)
)

app.include_router(
    create_assistant_router(require_permission)
)


@app.get("/")
def home():

    return {
        "name": "LESS",
        "slogan": "Less work. More impact.",
        "status": "online"
    }


@app.post("/auth/login")
def login(data: LoginRequest):

    connection = get_connection()

    try:

        user = connection.execute(
            """
            SELECT
                id,
                password_hash

            FROM users

            WHERE email = ?
            """,
            (data.email.strip().lower(),)
        ).fetchone()

        if user is None or not verify_password(
            data.password,
            user["password_hash"]
        ):

            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        user_id = user["id"]

    finally:

        connection.close()

    token = create_access_token(
        user_id
    )

    update_presence(
        user_id
    )

    return {
        "access_token": token,
        "token_type": "bearer"
    }


@app.get("/auth/me")
def get_my_profile(
    current_user: dict = Depends(get_current_user)
):

    return current_user


@app.get("/auth/permissions")
def get_my_permissions(
    current_user: dict = Depends(get_current_user)
):

    return {
        "role": current_user["role"],
        "permissions": sorted(
            get_permissions(current_user["role"])
        )
    }


@app.get("/employees")
def get_employees(
    search: str = "",
    department: str = "",
    position: str = "",
    current_user: dict = Depends(
        require_permission("view_employee_directory")
    )
):

    employees = search_employees(
        search=search,
        department=department,
        position=position
    )

    for employee in employees:

        employee["status"] = get_user_status(
            employee["id"]
        )["status"]

    return employees


@app.get("/employees/{employee_id}")
def employee_profile(
    employee_id: int,
    current_user: dict = Depends(
        require_permission("view_employee_directory")
    )
):

    employee = get_employee_profile(
        employee_id
    )

    if employee is None:

        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    employee["status"] = get_user_status(
        employee_id
    )["status"]

    return employee


@app.get("/organization")
def organization_chart(
    current_user: dict = Depends(
        require_permission("view_employee_directory")
    )
):

    return get_organization_chart()


@app.post("/presence/heartbeat")
def heartbeat(
    current_user: dict = Depends(get_current_user)
):

    update_presence(
        current_user["id"]
    )

    return {
        "status": "online"
    }


@app.get("/admin/users")
def get_admin_users(
    current_user: dict = Depends(
        require_permission("manage_users")
    )
):

    return search_employees()


@app.get("/management/overview")
def get_company_overview(
    current_user: dict = Depends(
        require_permission("view_company_overview")
    )
):

    connection = get_connection()

    try:

        employee_count = connection.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        department_count = connection.execute(
            "SELECT COUNT(*) FROM departments"
        ).fetchone()[0]

        return {
            "total_employees": employee_count,
            "total_departments": department_count
        }

    finally:

        connection.close()

# Frontend Integration

from pathlib import Path
from fastapi.staticfiles import StaticFiles

FRONTEND_PATH = (
    Path(__file__).resolve().parent.parent
    / "frontend"
)

app.mount(
    "/app",
    StaticFiles(
        directory=FRONTEND_PATH,
        html=True
    ),
    name="frontend"
)
