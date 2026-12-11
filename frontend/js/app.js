import { toggleQuickAssistant, closeQuickAssistant } from "./quick-assistant.js?v=15";
import { initializeLessie } from "./lessie.js";
import { renderDocuments } from "./documents.js";
import { renderAssistant } from "./assistant.js";
import { renderAdmin } from "./admin.js";
import { renderHR } from "./hr.js";
import { renderEarnings } from "./earnings.js";
import { renderTime } from "./time.js";
import { renderInbox } from "./inbox.js";
import { renderMessages } from "./messages.js";
import { renderOrganization } from "./organization.js";
import { renderPeople } from "./people.js";

import {
    renderNavigation,
    getPageFromHash,
    setActivePage,
    navigateTo,
    getIcon
} from "./navigation.js";

import { renderHeader } from "./header.js?v=14";

import {
    initializeTheme,
    getTheme,
    setTheme
} from "./theme.js?v=3";

import { renderDashboard } from "./dashboard.js";
import { renderProfile } from "./profile.js";
import { renderLogin } from "./login.js";

import {
    getSession,
    logout,
    sendHeartbeat
} from "./auth.js";

import { clearToken } from "./api.js";


/* Application State */

let currentUser = null;
let currentPermissions = [];
let heartbeatTimer = null;

let workspaceLayout = null;
let loginContainer = null;

let workspaceInitialized = false;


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


/* Stylesheets */

function loadStyles() {
    const styles = [
        "../css/header.css",
        "../css/dashboard.css",
        "../css/profile.css",
        "../css/login-screen.css",
        "../css/people.css",
        "../css/organization.css",
        "../css/messages.css",
        "../css/inbox.css",
        "../css/time.css",
        "../css/earnings.css",
        "../css/lessie.css",
        "../css/quick-assistant.css",
        "../css/documents.css",
        "../css/assistant.css",
        "../css/admin.css",
        "../css/hr.css"
    ];

    styles.forEach(path => {
        const link = document.createElement("link");

        link.rel = "stylesheet";

        link.href = new URL(
            path,
            import.meta.url
        ).href;

        document.head.append(link);
    });
}


/* Settings */

function renderSettings(content) {
    content.replaceChildren();

    renderProfile(content, currentUser);

    const settings = document.createElement("section");

    settings.className = "glass-card settings-panel";

    settings.innerHTML = `
        <h1>Settings</h1>

        <div class="appearance-section">

            <h2>Appearance</h2>

            <p>Choose how your workspace looks.</p>

            <div class="theme-options">

                <button id="guide-light-mode"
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

                <button id="guide-dark-mode"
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

        <div class="account-session-section">

            <h2>Account session</h2>

            <p>Sign out of your LESS account.</p>

            <button id="guide-logout"
                type="button"
                class="less-logout-button"
            >
                Sign out
            </button>

        </div>
    `;

    const themeButtons = settings.querySelectorAll(
        "[data-theme-choice]"
    );

    function updateSelection() {
        themeButtons.forEach(button => {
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

    themeButtons.forEach(button => {
        button.addEventListener("click", () => {
            setTheme(button.dataset.themeChoice);

            updateSelection();
        });
    });

    settings.querySelector(
        ".less-logout-button"
    ).addEventListener("click", () => {
        stopHeartbeat();
        logout();
    });

    updateSelection();

    content.append(settings);
}


/* Page Rendering */

function renderPage() {
    if (!currentUser) {
        return;
    }

    const pageId = getPageFromHash();

    setActivePage(pageId);

    const content = document.getElementById(
        "page-content"
    );

    const title = PAGE_TITLES[pageId] || "Home";

    document.title = `${title} | LESS`;

    if (pageId === "dashboard") {
        renderDashboard(content, currentUser, currentPermissions);

        return;
    }

    if (pageId === "people") {
        renderPeople(content, currentUser);
        return;
    }

    if (pageId === "organization") {
        renderOrganization(content, currentUser);
        return;
    }

    if (pageId === "messages") {
        renderMessages(content, currentUser);
        return;
    }

    if (pageId === "inbox") {
        renderInbox(content, currentUser, currentPermissions);
        return;
    }

    if (pageId === "time") {
        renderTime(content, currentUser);
        return;
    }

    if (pageId === "earnings") {
        renderEarnings(content, currentUser);
        return;
    }

    if (pageId === "hr") {

        if (!currentPermissions.includes("manage_employee_documents")) {
            content.textContent = "Access denied.";
            return;
        }

        renderHR(content, currentUser);
        return;
    }

    if (pageId === "admin") {

        if (!currentPermissions.includes("manage_users")) {
            content.textContent = "Access denied.";
            return;
        }

        renderAdmin(content, currentUser);
        return;
    }

    if (pageId === "assistant") {

        if (!currentPermissions.includes("use_ai_assistant")) {
            content.textContent = "Access denied.";
            return;
        }

        renderAssistant(content, currentUser, currentPermissions);
        return;
    }

    if (pageId === "documents") {
        renderDocuments(content, currentUser);
        return;
    }

    if (pageId === "profile") {
        renderSettings(content);

        return;
    }

    const placeholder = document.createElement(
        "section"
    );

    placeholder.className =
        "glass-card page-placeholder";

    const heading = document.createElement("h1");
    heading.textContent = title;

    const description = document.createElement("p");

    description.textContent =
        "Workspace interface under development.";

    placeholder.append(heading, description);

    content.replaceChildren(placeholder);
}


/* Presence */

function stopHeartbeat() {
    if (heartbeatTimer !== null) {
        clearInterval(heartbeatTimer);
        heartbeatTimer = null;
    }
}


async function updatePresence() {
    try {
        await sendHeartbeat();

    } catch (error) {
        if (error.status === 401) {
            stopHeartbeat();
            showLogin();

        } else {
            console.warn("Presence update failed.");
        }
    }
}


function startHeartbeat() {
    stopHeartbeat();

    updatePresence();

    heartbeatTimer = setInterval(
        updatePresence,
        60000
    );
}


/* Login Screen */

function showLogin() {
    closeQuickAssistant();
    stopHeartbeat();

    currentUser = null;
    currentPermissions = [];

    clearToken();

    workspaceLayout.style.display = "none";

    const content = document.getElementById(
        "page-content"
    );

    content.replaceChildren();

    loginContainer.style.display = "block";

    document.title = "Sign in | LESS";

    history.replaceState(
        null,
        "",
        "#login"
    );

    renderLogin(
        loginContainer,
        async session => {
            showWorkspace(session);
        }
    );
}


/* Workspace */

function showWorkspace(session) {
    currentUser = session.user;

    currentPermissions = session.permissions;

    loginContainer.replaceChildren();
    loginContainer.style.display = "none";

    workspaceLayout.style.display = "";

    renderNavigation(currentPermissions);

    renderHeader(currentUser, currentPermissions);

    initializeLessie();

    const lessieLauncher = document.getElementById(
        "lessie-launcher"
    );

    const lessieIcon = lessieLauncher.querySelector(
        ".lessie-icon"
    );

    if (lessieIcon) {
        initializeLessie();
    }

    if (!workspaceInitialized) {
        lessieLauncher.addEventListener(
            "click",
            () => toggleQuickAssistant()
        );

        window.addEventListener(
            "hashchange",
            renderPage
        );

        workspaceInitialized = true;
    }

    if (
        !window.location.hash ||
        window.location.hash === "#login"
    ) {
        history.replaceState(
            null,
            "",
            "#dashboard"
        );
    }

    renderPage();

    startHeartbeat();
}


/* Initialization */

async function initializeApplication() {
    initializeTheme();

    loadStyles();

    workspaceLayout = document.querySelector(
        ".workspace-layout"
    );

    workspaceLayout.style.display = "none";

    loginContainer = document.createElement("div");

    loginContainer.id = "login-container";

    document.body.append(loginContainer);

    try {
        const session = await getSession();

        if (session) {
            showWorkspace(session);

        } else {
            showLogin();
        }

    } catch (error) {
        console.error(
            "Session initialization failed:",
            error
        );

        showLogin();
    }
}


initializeApplication();


