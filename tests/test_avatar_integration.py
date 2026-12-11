from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "frontend" / "js"


@pytest.mark.parametrize(
    "filename,expected_calls",
    [
        ("header.js", 1),
        ("people.js", 2),
        ("organization.js", 3),
        ("messages.js", 2),
    ],
)
def test_avatar_integration(filename, expected_calls):
    source = (JS / filename).read_text(
        encoding="utf-8-sig"
    )

    assert 'from "./avatar.js"' in source
    assert source.count("renderAvatar(") == expected_calls


def test_avatar_initials_fallback():
    source = (JS / "avatar.js").read_text(
        encoding="utf-8-sig"
    )

    assert "getInitials(name)" in source
    assert "element.textContent" in source


def test_avatar_authenticated_photo_service():
    source = (JS / "avatar.js").read_text(
        encoding="utf-8-sig"
    )

    assert "getProfilePhoto(user.id)" in source
    assert "user.profile_image" in source


def test_avatar_request_safety():
    source = (JS / "avatar.js").read_text(
        encoding="utf-8-sig"
    )

    assert "element.isConnected" in source
    assert "lessAvatarRequest" in source


def test_avatar_url_cleanup():
    source = (JS / "avatar.js").read_text(
        encoding="utf-8-sig"
    )

    assert "URL.createObjectURL" in source
    assert "URL.revokeObjectURL" in source


def test_avatar_error_fallback():
    source = (JS / "avatar.js").read_text(
        encoding="utf-8-sig"
    )

    assert "image.onerror" in source
    assert "catch" in source


def test_avatar_image_styling():
    source = (
        ROOT / "frontend" / "css" / "final-design.css"
    ).read_text(encoding="utf-8-sig")

    assert ".less-avatar-image" in source
    assert "object-fit: cover" in source
    assert "border-radius: 50%" in source
