from backend.demo_activity import cleanup_guard
import time
import shutil

from backend.demo_sessions import (
    DEMO_ROOT,
    SESSION_LIFETIME,
    is_valid_session_id
)


def cleanup_expired_workspaces():

    removed = 0

    if not DEMO_ROOT.exists():
        return removed

    for workspace in DEMO_ROOT.iterdir():

        if workspace.is_symlink():
            continue

        if not workspace.is_dir():
            continue

        if not is_valid_session_id(workspace.name):
            continue

        try:

            timestamp = workspace / "created_at.txt"

            if not timestamp.is_file():
                continue

            created_at = float(
                timestamp.read_text(encoding="utf-8")
            )

            age = time.time() - created_at

            if age >= SESSION_LIFETIME:

                with cleanup_guard(workspace.name) as safe:
                    if safe:
                        shutil.rmtree(workspace)
                        removed += 1

        except (OSError, ValueError):
            continue

    return removed


if __name__ == "__main__":

    removed = cleanup_expired_workspaces()

    print(f"Removed workspaces: {removed}")
