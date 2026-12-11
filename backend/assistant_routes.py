from backend.ai_rate_limit import check_ai_rate_limit
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response
)

from google.genai.errors import APIError

from backend.ai_config import is_ai_configured

from backend.assistant_schemas import AssistantRequest

from backend.assistant_service import ask_assistant


def create_assistant_router(require_permission):

    router = APIRouter(
        prefix="/assistant",
        tags=["LESS AI Assistant"]
    )

    use_assistant = require_permission(
        "use_ai_assistant"
    )

    @router.post("/ask")
    def ask_lessie(
        data: AssistantRequest,
        response: Response,
        current_user: dict = Depends(use_assistant)
    ):
        check_ai_rate_limit(current_user["id"])

        response.headers["Cache-Control"] = (
            "private, no-store"
        )

        if not is_ai_configured():

            raise HTTPException(
                status_code=503,
                detail="LESS AI is currently unavailable."
            )

        try:

            return ask_assistant(
                current_user=current_user,
                message=data.message
            )

        except HTTPException:

            raise

        except APIError:

            raise HTTPException(
                status_code=502,
                detail="The AI provider is currently unavailable."
            )

        except Exception:

            raise HTTPException(
                status_code=502,
                detail="Lessie could not process your request."
            )

    return router
