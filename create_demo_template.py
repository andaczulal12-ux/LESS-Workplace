import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(".env")

from backend.storage_config import STORAGE_ROOT
from backend.demo_context import set_workspace, reset_workspace


TEMPLATE_ROOT = STORAGE_ROOT / "demo_template"


def create_demo_template():

    if TEMPLATE_ROOT.exists():
        raise RuntimeError(
            "Demo template already exists."
        )

    TEMPLATE_ROOT.mkdir(parents=True)

    token = set_workspace(TEMPLATE_ROOT)

    try:

        from setup_demo import setup_demo

        setup_demo()

        database = TEMPLATE_ROOT / "less.db"

        if not database.is_file():
            raise RuntimeError(
                "Template database was not created."
            )

        print()
        print("SUCCESS: Clean demo template created.")

    finally:
        reset_workspace(token)


if __name__ == "__main__":
    create_demo_template()
