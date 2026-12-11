import pytest
from playwright.sync_api import expect

BASE_URL = "http://127.0.0.1:8002/app/"
PASSWORD = "LessDemo2026!"


def login(page):
    page.goto(BASE_URL)

    page.locator("#login-email").fill(
        "zeynep@less.example"
    )

    page.locator("#login-password").fill(PASSWORD)

    page.locator('button[type="submit"]').click()

    expect(
        page.locator("#nav-dashboard")
    ).to_be_visible(timeout=15000)


def open_assistant(page):
    page.locator("#lessie-launcher").click()

    expect(
        page.locator(".quick-assistant-panel")
    ).to_be_visible()


def test_lessie_launcher(page):
    login(page)

    expect(
        page.locator("#lessie-launcher")
    ).to_be_visible()


def test_lessie_image(page):
    login(page)

    image = page.locator("#lessie-launcher img")

    expect(image).to_be_visible()

    expect(image).to_have_js_property(
        "complete", True
    )

    assert image.evaluate(
        "(img) => img.naturalWidth"
    ) > 0


def test_quick_assistant_opens(page):
    login(page)
    open_assistant(page)

    expect(
        page.locator(".quick-assistant-header h2")
    ).to_have_text("Ask Lessie")


def test_quick_assistant_closes(page):
    login(page)
    open_assistant(page)

    page.locator(".quick-close").click()

    expect(
        page.locator(".quick-assistant-panel")
    ).to_have_count(0)


def test_quick_assistant_toggle(page):
    login(page)
    open_assistant(page)

    page.locator("#lessie-launcher").click()

    expect(
        page.locator(".quick-assistant-panel")
    ).to_have_count(0)


def test_escape_closes_assistant(page):
    login(page)
    open_assistant(page)

    page.keyboard.press("Escape")

    expect(
        page.locator(".quick-assistant-panel")
    ).to_have_count(0)


def test_open_full_assistant(page):
    login(page)
    open_assistant(page)

    page.locator(".quick-open-full").click()

    expect(
        page.locator(".quick-assistant-panel")
    ).to_have_count(0)

    expect(
        page.locator("#nav-assistant")
    ).to_have_class(
        __import__("re").compile("active")
    )


def test_assistant_mock_response(page):
    login(page)

    page.route(
        "**/assistant/ask",
        lambda route: route.fulfill(
            json={
                "assistant": "Lessie",
                "intent": "navigate",
                "message": "Let me show you!",
                "result": {
                    "target_id": "nav-documents"
                }
            }
        )
    )

    open_assistant(page)

    page.locator(
        ".quick-assistant-form input"
    ).fill("Where are my documents?")

    page.locator(
        ".quick-assistant-form button"
    ).click()

    expect(
        page.locator(".quick-assistant-chat")
    ).to_contain_text("Let me show you!")

    expect(
        page.locator(".quick-navigation-button")
    ).to_be_visible()


def test_lessie_flight(page):
    login(page)

    page.emulate_media(reduced_motion="no-preference")

    page.evaluate("""
        () => {
            window.lessieFlight = import(
                '/app/js/lessie.js'
            ).then(module =>
                module.flyLessieTo('nav-documents')
            );
        }
    """)

    expect(
        page.locator(".lessie-flying")
    ).to_be_visible(timeout=5000)

    expect(
        page.locator("#nav-documents")
    ).to_have_class(
        __import__("re").compile("lessie-target"),
        timeout=5000
    )

    assert page.evaluate(
        "() => window.lessieFlight"
    ) is True

    expect(
        page.locator(".lessie-flying")
    ).to_have_count(0)


def test_invalid_target_rejected(page):
    login(page)

    result = page.evaluate("""
        async () => {
            const module = await import(
                '/app/js/lessie.js'
            );

            return module.flyLessieTo(
                'invalid-target'
            );
        }
    """)

    assert result is False


def test_reduced_motion(page):
    login(page)

    page.emulate_media(reduced_motion="reduce")

    page.evaluate("""
        () => {
            window.lessieFlight = import(
                '/app/js/lessie.js'
            ).then(module =>
                module.flyLessieTo('nav-documents')
            );
        }
    """)

    expect(
        page.locator("#nav-documents")
    ).to_have_class(
        __import__("re").compile("lessie-target")
    )

    expect(
        page.locator(".lessie-flying")
    ).to_have_count(0)

    assert page.evaluate(
        "() => window.lessieFlight"
    ) is True


def test_ai_unavailable(page):
    login(page)

    page.route(
        "**/assistant/ask",
        lambda route: route.fulfill(
            status=503,
            json={"detail": "AI unavailable"}
        )
    )

    open_assistant(page)

    page.locator(
        ".quick-assistant-form input"
    ).fill("Find my documents")

    page.locator(
        ".quick-assistant-form button"
    ).click()

    expect(
        page.locator(".quick-assistant-chat")
    ).to_contain_text(
        "AI is currently unavailable."
    )
