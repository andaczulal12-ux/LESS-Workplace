
// LESS - Application Entry Point

import {
    renderNavigation,
    getPageFromHash,
    setActivePage,
    navigateTo,
    getIcon
} from "./navigation.js";


/*
    Temporary frontend preview.

    These permissions are only used to
    preview the interface.

    They do not grant backend access.

    Replace with authenticated permissions
    during frontend/backend integration.
*/

const PREVIEW_PERMISSIONS = [
    "view_own_profile",
    "view_employee_directory",
    "send_messages",
    "view_department_emails",
    "view_own_work_hours",
    "view_own_earnings",
    "view_own_documents",
    "use_ai_assistant"
];


const PAGE_TITLES = {
    dashboard: "Home",
    people: "People",
    organization: "Organization",
    messages: "Messages",
    inbox: "Inbox",
    time: "Time",
    earnings: "Earnings",
    documents: "Documents",
    profile: "Settings",
    assistant: "Lessie Assistant",
    hr: "HR Center",
    admin: "Administration"
};


function renderPage() {
    const pageId = getPageFromHash();

    setActivePage(pageId);

    const content = document.getElementById(
        "page-content"
    );

    const title = PAGE_TITLES[pageId];

    content.replaceChildren();

    const panel = document.createElement("section");

    panel.className =
        "glass-card page-placeholder";

    const heading = document.createElement("h1");

    heading.textContent = title;

    const description = document.createElement("p");

    description.textContent =
        "Workspace interface under development.";

    panel.append(heading, description);

    content.append(panel);

    document.title =
        `${title} | LESS Workplace`;
}


function initializeApplication() {
    renderNavigation(PREVIEW_PERMISSIONS);

    document.getElementById(
        "lessie-icon"
    ).innerHTML = getIcon("sparkle");

    document.getElementById(
        "lessie-launcher"
    ).addEventListener("click", () => {
        navigateTo("assistant");
    });

    window.addEventListener(
        "hashchange",
        renderPage
    );

    renderPage();
}


initializeApplication();
