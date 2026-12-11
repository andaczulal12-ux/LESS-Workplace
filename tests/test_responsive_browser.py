import pytest
from playwright.sync_api import expect


BASE_URL = "http://127.0.0.1:8002/app/"

SCREEN_SIZES = [
    (1440, 900),
    (1024, 768),
    (768, 1024),
    (390, 844),
    (360, 800),
]


@pytest.fixture
def workspace(page):

    page.goto(BASE_URL)

    page.locator("#login-email").fill(
        "zeynep@less.example"
    )

    page.locator("#login-password").fill(
        "LessDemo2026!"
    )

    page.locator("#login-password").press("Enter")

    expect(
        page.locator("#nav-dashboard")
    ).to_be_visible(timeout=15000)

    return page


@pytest.mark.parametrize("width,height", SCREEN_SIZES)
def test_responsive_dashboard(workspace, width, height):

    workspace.set_viewport_size({
        "width": width,
        "height": height
    })

    expect(
        workspace.locator("#page-content h1")
    ).to_be_visible()

    assert workspace.evaluate(
        """() => document.documentElement.scrollWidth
        <= window.innerWidth + 2"""
    )


@pytest.mark.parametrize("width,height", SCREEN_SIZES)
def test_responsive_navigation(workspace, width, height):

    workspace.set_viewport_size({
        "width": width,
        "height": height
    })

    expect(
        workspace.locator("#nav-people")
    ).to_be_visible()

    workspace.locator("#nav-people").click()

    expect(
        workspace.locator("#nav-people")
    ).to_have_class(
        __import__("re").compile(r"\bactive\b")
    )

    expect(
        workspace.locator("#page-content h1")
    ).to_be_visible()


@pytest.mark.parametrize("width,height", SCREEN_SIZES)
def test_responsive_lessie(workspace, width, height):

    workspace.set_viewport_size({
        "width": width,
        "height": height
    })

    workspace.locator("#lessie-launcher").click()

    panel = workspace.locator(
        ".quick-assistant-panel"
    )

    expect(panel).to_be_visible()

    bounds = panel.bounding_box()

    assert bounds is not None
    assert bounds["x"] >= -2
    assert bounds["y"] >= -2
    assert bounds["x"] + bounds["width"] <= width + 2
    assert bounds["y"] + bounds["height"] <= height + 2
