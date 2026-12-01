from contextlib import asynccontextmanager

import jwt

from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from backend.database import get_connection, init_database
from backend.security import (
    verify_password,
    create_access_token,
    decode_access_token
)
from backend.permissions import (
    get_permissions,
    check_permission
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    yield


app = FastAPI(
    title="LESS Workplace",
    lifespan=lifespan
)

bearer_scheme = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    email: str
    password: str


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise unauthorized

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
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
            JOIN roles ON users.role_id = roles.id
            JOIN departments ON users.department_id = departments.id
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
        current_user: dict = Depends(get_current_user)
    ):
        check_permission(current_user, permission)
        return current_user

    return permission_checker


def fetch_employees():
    connection = get_connection()

    try:
        employees = connection.execute(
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
            ORDER BY users.id
            """
        ).fetchall()

        return [dict(employee) for employee in employees]

    finally:
        connection.close()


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
            SELECT id, password_hash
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

        return {
            "access_token": create_access_token(user["id"]),
            "token_type": "bearer"
        }

    finally:
        connection.close()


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
    current_user: dict = Depends(
        require_permission("view_employee_directory")
    )
):
    return fetch_employees()


@app.get("/admin/users")
def get_admin_users(
    current_user: dict = Depends(
        require_permission("manage_users")
    )
):
    return fetch_employees()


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