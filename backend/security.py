import os
import jwt

from datetime import datetime, timedelta, timezone
from pwdlib import PasswordHash


password_hasher = PasswordHash.recommended()

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(
    password: str,
    hashed_password: str
) -> bool:

    return password_hasher.verify(
        password,
        hashed_password
    )


def create_access_token(
    user_id: int,
    token_version: int = 1,
    workspace_id: str | None = None
) -> str:

    if not SECRET_KEY:
        raise RuntimeError(
            "JWT_SECRET_KEY is not set."
        )

    expiration = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expiration,
        "ver": token_version
    }

    if workspace_id is not None:
        payload["workspace"] = workspace_id

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> dict:

    if not SECRET_KEY:
        raise RuntimeError(
            "JWT_SECRET_KEY is not set."
        )

    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        options={
            "require": ["sub", "exp", "ver"]
        }
    )

    version = payload["ver"]

    if type(version) is not int or version < 1:
        raise jwt.InvalidTokenError(
            "Invalid token version."
        )

    return payload
