from fastapi import HTTPException
import re
from pathlib import Path

import pytest

from backend.assistant_navigation import (
    NAVIGATION_TARGETS,
    get_navigation
)

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "frontend" / "js"

TARGETS = [
    (name, data)
    for name, data in NAVIGATION_TARGETS.items()
    if not data["target_id"].startswith("nav-")
]


@pytest.mark.parametrize("name,data", TARGETS)
def test_target_in_navigation_engine(name, data):
    source = (JS / "navigation-engine.js").read_text(
        encoding="utf-8-sig"
    )
    assert f'"{data["target_id"]}"' in source


@pytest.mark.parametrize("name,data", TARGETS)
def test_target_in_lessie_allowlist(name, data):
    source = (JS / "lessie.js").read_text(
        encoding="utf-8-sig"
    )
    assert f'"{data["target_id"]}"' in source


@pytest.mark.parametrize("name,data", TARGETS)
def test_target_exists_in_interface(name, data):
    excluded = {
        "lessie.js",
        "navigation-engine.js",
        "quick-assistant.js",
        "assistant.js",
        "assistant-service.js"
    }

    source = "\n".join(
        path.read_text(encoding="utf-8-sig")
        for path in JS.glob("*.js")
        if path.name not in excluded
    )

    target = re.escape(data["target_id"])
    pattern = rf"""id\s*=\s*["']{target}["']"""

    assert re.search(pattern, source), (
        f"Missing interface ID: {data['target_id']}"
    )


def test_employee_cannot_access_hr_upload():
    user = {
        "id": 6,
        "role": "Employee",
        "department": "IT"
    }

    try:
        result = get_navigation(
            user,
            "upload_document_button"
        )
    except HTTPException as error:
        assert error.status_code == 403
        return
    except PermissionError:
        return

    assert not result or (
        result.get("target_id") != "guide-upload-document"
    )


def test_quick_assistant_integration():
    source = (JS / "quick-assistant.js").read_text(
        encoding="utf-8-sig"
    )

    assert "await handleAdvancedGuidance(response)" in source


def test_full_assistant_integration():
    source = (JS / "assistant.js").read_text(
        encoding="utf-8-sig"
    )

    assert "await guideToTarget(guideId)" in source
