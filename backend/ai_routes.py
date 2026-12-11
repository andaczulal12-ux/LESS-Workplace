from backend.ai_rate_limit import check_ai_rate_limit
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Query
)

from google.genai.errors import APIError

from backend.ai_config import (
    AI_MODEL,
    is_ai_configured
)

from backend.ai_email_processing import (
    process_email
)

from backend.ai_batch_processing import (
    process_pending_emails
)


def create_ai_router(require_permission):

    router = APIRouter(
        prefix="/ai",
        tags=["AI Intelligence"]
    )

    use_ai = require_permission(
        "use_ai_assistant"
    )

    manage_ai = require_permission(
        "assign_email_department"
    )

    @router.get("/status")
    def ai_status(
        current_user: dict = Depends(use_ai)
    ):

        return {
            "configured": is_ai_configured(),
            "model": AI_MODEL
        }

    @router.post("/emails/process-pending")
    def process_pending(
        limit: int = Query(
            default=5,
            ge=1,
            le=5
        ),
        current_user: dict = Depends(manage_ai)
    ):
        check_ai_rate_limit(current_user["id"], cost=limit)

        if not is_ai_configured():

            raise HTTPException(
                status_code=503,
                detail="LESS AI is not configured."
            )

        try:

            return process_pending_emails(
                current_user["id"],
                limit
            )

        except PermissionError:

            raise HTTPException(
                status_code=403,
                detail="AI processing is not permitted."
            )

    @router.post("/emails/{email_id}/process")
    def process_single_email(
        email_id: int = Path(gt=0),
        current_user: dict = Depends(manage_ai)
    ):
        check_ai_rate_limit(current_user["id"])

        if not is_ai_configured():

            raise HTTPException(
                status_code=503,
                detail="LESS AI is not configured."
            )

        try:

            return process_email(
                current_user["id"],
                email_id
            )

        except PermissionError:

            raise HTTPException(
                status_code=403,
                detail="AI processing is not permitted."
            )

        except LookupError:

            raise HTTPException(
                status_code=404,
                detail="Email not found."
            )

        except APIError:

            raise HTTPException(
                status_code=502,
                detail="AI provider request failed."
            )

        except Exception:

            raise HTTPException(
                status_code=502,
                detail="AI processing failed."
            )

    return router
