from threading import RLock

from fastapi import HTTPException

from backend.demo_security import is_demo_mode
from backend.demo_context import get_workspace


MAX_STORAGE_BYTES = 50 * 1024 * 1024

storage_lock = RLock()


def get_storage_usage():

    workspace = get_workspace()

    if workspace is None:
        return 0

    storage = workspace / "storage"

    if not storage.exists():
        return 0

    return sum(
        path.stat().st_size
        for path in storage.rglob("*")
        if path.is_file() and not path.is_symlink()
    )


def check_storage_quota(incoming_bytes):

    if not is_demo_mode():
        return

    if get_workspace() is None:
        raise HTTPException(
            status_code=403,
            detail="Demo workspace required."
        )

    if incoming_bytes < 0:
        raise ValueError("Invalid file size.")

    if get_storage_usage() + incoming_bytes > MAX_STORAGE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Demo storage limit reached."
        )


def write_with_quota(destination, data):

    if not is_demo_mode():
        return destination.write(data)

    with storage_lock:

        destination.flush()

        check_storage_quota(len(data))

        written = destination.write(data)

        destination.flush()

        return written
