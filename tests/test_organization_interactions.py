import pytest
from playwright.sync_api import expect

BASE_URL = "http://127.0.0.1:8002/app/"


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
        page.locator("#nav-people")
    ).to_be_visible(timeout=15000)

    return page


def test_profile_message_navigation(workspace):

    workspace.locator("#nav-people").click()

    card = workspace.locator(".employee-card").filter(
        has_text="Alexander Weber"
    )

    card.locator(".employee-profile-button").click()

    dialog = workspace.locator(
        ".employee-profile-dialog[open]"
    )

    expect(dialog).to_be_visible()

    dialog.get_by_role(
        "button", name="Send message"
    ).click()

    expect(
        workspace.locator(".chat-header h2")
    ).to_have_text("Alexander Weber")

    expect(
        workspace.locator(".chat-composer")
    ).to_be_visible()


@pytest.mark.parametrize(
    "label",
    ["Employees", "Leadership", "Departments"]
)
def test_organization_statistics(workspace, label):

    workspace.locator("#nav-organization").click()

    workspace.get_by_role(
        "button", name=f"View {label}:", exact=False
    ).click()

    dialog = workspace.locator(
        ".organization-stat-dialog[open]"
    )

    expect(dialog).to_be_visible()
    expect(dialog.locator("h2")).to_have_text(label)

    if label == "Departments":
        expect(dialog.locator("summary").first).to_be_visible()
    else:
        expect(
            dialog.locator(".organization-detail-row").first
        ).to_be_visible()


def test_department_employee_profile(workspace):

    workspace.locator("#nav-organization").click()

    workspace.get_by_role(
        "button", name="View Departments:", exact=False
    ).click()

    dialog = workspace.locator(
        ".organization-stat-dialog[open]"
    )

    dialog.locator("summary").filter(
        has_text="Management"
    ).click()

    dialog.get_by_role(
        "button", name="Alexander Weber", exact=False
    ).click()

    expect(
        workspace.locator(
            ".employee-profile-dialog[open] .employee-dialog-name"
        )
    ).to_have_text("Alexander Weber")
