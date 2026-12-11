import os

from fastapi import HTTPException


def is_demo_mode() -> bool:
    return os.getenv(
        "LESS_DEMO_MODE", "false"
    ).strip().lower() in {"true", "1", "yes"}


def protect_demo_data():
    if is_demo_mode():
        raise HTTPException(
            status_code=403,
            detail=(
                "This action is restricted "
                "in the public demonstration."
            )
        )
