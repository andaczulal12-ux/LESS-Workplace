import time
import shutil
import sqlite3

from pathlib import Path
from threading import Lock

from backend.demo_sessions import (
    DEMO_ROOT,
    create_session_id,
    get_session_path
)

from backend.storage_config import STORAGE_ROOT


TEMPLATE_ROOT = STORAGE_ROOT / "demo_template"

MAX_WORKSPACES = 20

workspace_lock = Lock()


def create_workspace():

    with workspace_lock:

        DEMO_ROOT.mkdir(
            parents=True,
            exist_ok=True
        )

        active_workspaces = [
            path for path in DEMO_ROOT.iterdir()
            if path.is_dir()
        ]

        if len(active_workspaces) >= MAX_WORKSPACES:
            raise RuntimeError(
                "Demo capacity reached."
            )

        template_db = TEMPLATE_ROOT / "less.db"
        template_storage = TEMPLATE_ROOT / "storage"

        if not template_db.is_file():
            raise RuntimeError(
                "Demo template is not available."
            )

        session_id = create_session_id()
        workspace = get_session_path(session_id)

        workspace.mkdir(exist_ok=False)

        try:

            source = sqlite3.connect(
                template_db.as_uri() + "?mode=ro",
                uri=True
            )

            try:
                destination = sqlite3.connect(
                    workspace / "less.db"
                )

                try:
                    source.backup(destination)
                finally:
                    destination.close()

            finally:
                source.close()

            if template_storage.is_dir():

                shutil.copytree(
                    template_storage,
                    workspace / "storage"
                )

            else:

                (workspace / "storage").mkdir()

            (workspace / "created_at.txt").write_text(str(time.time()), encoding="utf-8")

            return session_id, workspace

        except BaseException:

            shutil.rmtree(
                workspace,
                ignore_errors=True
            )

            raise
