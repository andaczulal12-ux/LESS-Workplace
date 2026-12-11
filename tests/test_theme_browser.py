import re
from pathlib import Path
from playwright.sync_api import expect

BASE_URL = "http://127.0.0.1:8002/app/"

def test_default_light_mode(page):
    page.goto(BASE_URL)

    expect(page.locator("html")).to_have_attribute(
        "data-theme", "light"
    )

    page.evaluate(
        "localStorage.setItem('less-theme', 'dark')"
    )

    page.reload()

    expect(page.locator("html")).to_have_attribute(
        "data-theme", "light"
    )
