from backend.demo_security import protect_demo_data
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File
)

from fastapi.responses import FileResponse

from backend.profile_photo import (
    save_profile_photo,
    get_profile_photo
)


def create_profile_photo_router(require_permission):

    router = APIRouter(
        prefix="/profile",
        tags=["Profile Photos"]
    )

    @router.post("/photo")
    def upload_my_photo(
        file: UploadFile = File(...),
        current_user=Depends(
            require_permission("view_own_profile")
        )
    ):
        protect_demo_data()

        try:

            return save_profile_photo(
                current_user["id"],
                file.file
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


    @router.get("/photo/{employee_id}")
    def download_profile_photo(
        employee_id: int,
        current_user=Depends(
            require_permission(
                "view_employee_directory"
            )
        )
    ):

        try:

            path = get_profile_photo(employee_id)

            return FileResponse(
                path,
                media_type="image/webp",
                headers={
                    "Cache-Control": "private, no-store",
                    "X-Content-Type-Options": "nosniff"
                }
            )

        except LookupError as error:

            raise HTTPException(
                status_code=404,
                detail=str(error)
            ) from error

    return router
