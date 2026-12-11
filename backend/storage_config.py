import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

STORAGE_ROOT = Path(
    os.getenv(
        "LESS_STORAGE_PATH",
        str(PROJECT_ROOT / "storage")
    )
).resolve()
