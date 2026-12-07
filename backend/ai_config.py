import os

from google import genai
from google.genai import types


AI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.1-flash-lite"
)

AI_TIMEOUT_MS = 30000
AI_MAX_INPUT_LENGTH = 25000
AI_MAX_OUTPUT_TOKENS = 1024


def is_ai_configured() -> bool:
    return bool(
        os.getenv("GEMINI_API_KEY", "").strip()
    )


def create_ai_client():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key:
        raise RuntimeError(
            "LESS AI is not configured."
        )

    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=AI_TIMEOUT_MS
        )
    )