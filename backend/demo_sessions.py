import re
import secrets

from pathlib import Path


SESSION_PATTERN = re.compile(r"[a-f0-9]{64}")

SESSION_LIFETIME = 3600

DEMO_ROOT = (
    Path(__file__).resolve().parent.parent
    / "storage"
    / "demo_sessions"
)


def create_session_id() -> str:
    return secrets.token_hex(32)


def is_valid_session_id(session_id: str) -> bool:

    if not isinstance(session_id, str):
        return False

    return SESSION_PATTERN.fullmatch(session_id) is not None


def get_session_path(session_id: str) -> Path:

    if not is_valid_session_id(session_id):
        raise ValueError("Invalid demo session.")

    root = DEMO_ROOT.resolve()
    path = (root / session_id).resolve()

    if path.parent != root:
        raise ValueError("Invalid workspace path.")

    return path
