
import {
    renderNavigation,
    getPageFromHash,
    setActivePage,
    navigateTo,
    getIcon
} from "./navigation.js";

import { renderHeader } from "./header.js";

import {
    initializeTheme,
    getTheme,
    setTheme
} from "./theme.js";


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


function loadHeaderStyles() {
    const stylesheet = document.createElement("link");

    stylesheet.rel = "stylesheet";

    stylesheet.href = new URL(
        "../css/header.css",
        import.meta.url
    ).href;

    document.head.append(stylesheet);
}


function renderSettings(content) {
    content.innerHTML = `
        <section class="glass-card settings-panel">

            <h1>Settings</h1>

            <div class="appearance-section">

                <h2>Appearance</h2>

                <p>Choose how your workspace looks.</p>

                <div class="theme-options">

                    <button
                        type="button"
                        class="theme-option"
                        data-theme-choice="light"
                    >
                        <div class="theme-preview light-preview">
                            <div class="preview-sidebar"></div>
                            <div class="preview-content">
                                <div></div>
                                <div></div>
                            </div>
                        </div>

                        <span>Light Mode</span>
                    </button>

                    <button
                        type="button"
                        class="theme-option"
                        data-theme-choice="dark"
                    >
                        <div class="theme-preview dark-preview">
                            <div class="preview-sidebar"></div>
                            <div class="preview-content">
                                <div></div>
                                <div></div>
                            </div>
                        </div>

                        <span>Dark Mode</span>
                    </button>

                </div>

            </div>

        </section>
    `;

    const buttons = content.querySelectorAll(
        "[data-theme-choice]"
    );

    function updateSelection() {
        buttons.forEach(button => {
            const selected =
                button.dataset.themeChoice === getTheme();

            button.classList.toggle(
                "selected",
                selected
            );

            button.setAttribute(
                "aria-pressed",
                String(selected)
            );
        });
    }

    buttons.forEach(button => {
        button.addEventListener("click", () => {
            setTheme(button.dataset.themeChoice);
            updateSelection();
        });
    });

    updateSelection();
}


function renderPage() {
    const pageId = getPageFromHash();

    setActivePage(pageId);

    const content = document.getElementById(
        "page-content"
    );

    document.title =
        (PAGE_TITLES[pageId] || "Home")
        + " | LESS Workplace";

    if (pageId === "profile") {
        renderSettings(content);
        return;
    }

    const panel = document.createElement("section");
    const heading = document.createElement("h1");
    const description = document.createElement("p");

    panel.className = "glass-card page-placeholder";

    heading.textContent =
        PAGE_TITLES[pageId] || "Home";

    description.textContent =
        "Workspace interface under development.";

    panel.append(heading, description);

    content.replaceChildren(panel);
}


function initializeApplication() {
    initializeTheme();

    loadHeaderStyles();

    renderNavigation(PREVIEW_PERMISSIONS);

    renderHeader();

    document.getElementById("lessie-icon").innerHTML =
        getIcon("sparkle");

    document.getElementById("lessie-launcher")
        .addEventListener("click", () => {
            navigateTo("assistant");
        });

    window.addEventListener(
        "hashchange",
        renderPage
    );

    renderPage();
}


initializeApplication();
