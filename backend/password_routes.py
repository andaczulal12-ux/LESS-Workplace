from backend.demo_security import protect_demo_data
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.password_service import change_password


class PasswordChangeRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(
        min_length=1,
        max_length=128
    )

    new_password: str = Field(
        min_length=12,
        max_length=128
    )


def create_password_router(require_permission):

    router = APIRouter(
        prefix="/profile",
        tags=["Password Management"]
    )

    @router.post("/password")
    def update_my_password(
        data: PasswordChangeRequest,
        current_user=Depends(
            require_permission("view_own_profile")
        )
    ):
        protect_demo_data()

        try:

            return change_password(
                current_user["id"],
                data.current_password,
                data.new_password
            )

        except ValueError as error:

            raise HTTPException(
                status_code=400,
                detail=str(error)
            ) from error

        except LookupError as error:

            raise HTTPException(
                status_code=404,
                detail=str(error)
            ) from error

    return router
