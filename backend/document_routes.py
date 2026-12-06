import sqlite3

from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Form,
    File,
    UploadFile
)

from fastapi.responses import FileResponse

from backend.document_categories import (
    get_document_categories
)

from backend.document_search import (
    search_documents
)

from backend.document_upload import (
    upload_document
)

from backend.document_download import (
    get_document_for_download
)


def create_document_router(require_permission):

    router = APIRouter(
        prefix="/documents",
        tags=["Documents"]
    )

    view_documents = require_permission(
        "view_own_documents"
    )

    manage_documents = require_permission(
        "manage_employee_documents"
    )


    @router.get("/categories")
    def categories_route(

        scope: Literal["personal", "company"] | None = None,

        current_user: dict = Depends(view_documents)
    ):

        return get_document_categories(scope)


    @router.get("")
    def documents_route(

        search: str = Query(
            default="",
            max_length=200
        ),

        scope: Literal["personal", "company"] | None = None,

        category_id: int | None = Query(
            default=None,
            gt=0
        ),

        limit: int = Query(
            default=50,
            ge=1,
            le=100
        ),

        offset: int = Query(
            default=0,
            ge=0
        ),

        current_user: dict = Depends(view_documents)
    ):

        return search_documents(

            user_id=current_user["id"],

            search=search,

            scope=scope,

            category_id=category_id,

            limit=limit,

            offset=offset
        )


    @router.post("/upload", status_code=201)
    async def upload_document_route(

        title: str = Form(
            min_length=1,
            max_length=200
        ),

        description: str = Form(
            default="",
            max_length=2000
        ),

        category_id: int = Form(gt=0),

        scope: Literal["personal", "company"] = Form(),

        owner_id: int | None = Form(
            default=None,
            gt=0
        ),

        file: UploadFile = File(),

        current_user: dict = Depends(manage_documents)
    ):

        try:

            return await upload_document(

                uploaded_by=current_user["id"],

                title=title,

                description=description,

                category_id=category_id,

                scope=scope,

                owner_id=owner_id,

                file=file
            )

        except ValueError as error:

            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        except LookupError as error:

            raise HTTPException(
                status_code=404,
                detail=str(error)
            )

        except PermissionError:

            raise HTTPException(
                status_code=403,
                detail="Document upload is not permitted."
            )

        except sqlite3.IntegrityError:

            raise HTTPException(
                status_code=409,
                detail="Document could not be saved."
            )

        finally:

            await file.close()


    @router.get("/{document_id}/download")
    def download_document_route(

        document_id: int,

        current_user: dict = Depends(view_documents)
    ):

        try:

            document = get_document_for_download(

                user_id=current_user["id"],

                document_id=document_id
            )

        except LookupError:

            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        return FileResponse(

            path=document["file_path"],

            filename=document["original_filename"],

            media_type="application/pdf",

            content_disposition_type="attachment",

            headers={

                "Cache-Control": "private, no-store",

                "X-Content-Type-Options": "nosniff",

                "X-Frame-Options": "DENY"
            }
        )


    return router