from backend.demo_security import protect_demo_data
from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)

from backend.admin_service import (
    get_admin_options,
    create_employee
)

from backend.admin_update import update_employee


class EmployeeCreateRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(
        min_length=2,
        max_length=100
    )

    email: str = Field(
        min_length=5,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )

    password: str = Field(
        min_length=12,
        max_length=128
    )

    position: str = Field(
        min_length=2,
        max_length=100
    )

    role_id: int = Field(gt=0)

    department_id: int = Field(gt=0)


class EmployeeUpdateRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    position: str = Field(
        min_length=2,
        max_length=100
    )

    role_id: int = Field(gt=0)

    department_id: int = Field(gt=0)


def create_admin_router(require_permission):

    router = APIRouter(
        prefix="/admin",
        tags=["Administration"]
    )

    @router.get("/options")
    def admin_options(
        current_user=Depends(
            require_permission("manage_users")
        )
    ):

        return get_admin_options()


    @router.post("/users", status_code=201)
    def create_user(
        data: EmployeeCreateRequest,
        current_user=Depends(
            require_permission("manage_roles")
        )
    ):
        protect_demo_data()

        try:

            return create_employee(
                **data.model_dump()
            )

        except PermissionError as error:

            raise HTTPException(
                status_code=403,
                detail=str(error)
            ) from error

        except ValueError as error:

            raise HTTPException(
                status_code=400,
                detail=str(error)
            ) from error


    @router.patch("/users/{employee_id}")
    def update_user(
        employee_id: int,
        data: EmployeeUpdateRequest,
        current_user=Depends(
            require_permission("manage_roles")
        )
    ):
        protect_demo_data()

        try:

            return update_employee(
                employee_id=employee_id,
                admin_id=current_user["id"],
                **data.model_dump()
            )

        except PermissionError as error:

            raise HTTPException(
                status_code=403,
                detail=str(error)
            ) from error

        except LookupError as error:

            raise HTTPException(
                status_code=404,
                detail=str(error)
            ) from error

        except ValueError as error:

            raise HTTPException(
                status_code=400,
                detail=str(error)
            ) from error

    return router
