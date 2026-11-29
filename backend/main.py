from contextlib import asynccontextmanager
from fastapi import FastAPI
from backend.database import get_connection, init_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    yield


app = FastAPI(
    title="LESS Workplace",
    lifespan=lifespan
)


@app.get("/")
def home():
    return {
        "name": "LESS",
        "slogan": "Less work. More impact.",
        "status": "online"
    }


@app.get("/employees")
def get_employees():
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