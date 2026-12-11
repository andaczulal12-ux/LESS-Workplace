import re
import pytest

from playwright.sync_api import expect


BASE_URL = "http://127.0.0.1:8002/app/"
PASSWORD = "LessDemo2026!"


def login(page, email):

    page.goto(BASE_URL)

    page.locator("#login-email").fill(email)

    page.locator("#login-password").fill(PASSWORD)

    page.locator('button[type="submit"]').click()

    expect(
        page.locator("#nav-dashboard")
    ).to_be_visible(timeout=15000)


@pytest.mark.parametrize("route, heading", [
    ("people", "People"),
    ("organization", "Organization"),
    ("messages", "Messages"),
    ("inbox", "Inbox"),
    ("time", "Time"),
    ("earnings", "Earnings"),
    ("documents", "Document Center"),
    ("profile", "Profile|Settings"),
    ("assistant", "Meet Lessie"),
])
def test_workspace_pages(page, route, heading):

    errors = []

    page.on(
        "pageerror",
        lambda error: errors.append(str(error))
    )

    login(page, "zeynep@less.example")

    page.evaluate(
        "(route) => window.location.hash = route",
        route
    )

    expect(
        page.locator("#page-content h1").first
    ).to_have_text(
        re.compile(heading, re.IGNORECASE),
        timeout=10000
    )

    assert not errors, errors


def test_hr_page(page):

    login(page, "priya@less.example")

    page.evaluate("window.location.hash = 'hr'")

    expect(
        page.locator(".hr-page h1")
    ).to_have_text("HR Center", timeout=10000)


def test_admin_page(page):

    login(page, "minjun@less.example")

    page.evaluate("window.location.hash = 'admin'")

    expect(
        page.locator(".admin-page h1")
    ).to_have_text("User management", timeout=10000)


def test_documents_load(page):

    login(page, "zeynep@less.example")

    page.evaluate("window.location.hash = 'documents'")

    expect(
        page.locator(".documents-file-card").first
    ).to_be_visible(timeout=10000)
