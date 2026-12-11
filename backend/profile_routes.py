from backend.demo_security import protect_demo_data
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.profile_service import update_profile


class ProfileUpdateRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(
        min_length=2,
        max_length=100
    )


def create_profile_router(require_permission):

    router = APIRouter(
        prefix="/profile",
        tags=["Profile"]
    )

    @router.patch("/me")
    def update_my_profile(
        data: ProfileUpdateRequest,
        current_user=Depends(
            require_permission("view_own_profile")
        )
    ):
        protect_demo_data()

        try:

            return update_profile(
                current_user["id"],
                data.full_name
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
