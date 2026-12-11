import os
import shutil

import uvicorn

from dotenv import load_dotenv

load_dotenv(".env")


def prepare_demo():

    demo_mode = os.getenv(
        "LESS_DEMO_MODE", "false"
    ).strip().lower() == "true"

    if not demo_mode:
        return

    from create_demo_template import (
        TEMPLATE_ROOT,
        create_demo_template
    )

    database = TEMPLATE_ROOT / "less.db"

    if not database.is_file():

        if TEMPLATE_ROOT.exists():
            shutil.rmtree(TEMPLATE_ROOT)

        create_demo_template()

    print("LESS demo template is ready.")


if __name__ == "__main__":

    prepare_demo()

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        workers=1,
        reload=False
    )
