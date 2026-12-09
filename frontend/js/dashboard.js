import { renderRecentDocuments } from './dashboard-documents.js';

import {
    getIcon,
    navigateTo,
    updateBadge
} from "./navigation.js";

import {
    renderDashboardInbox
} from "./dashboard-inbox.js";

import {
    renderQuickAccess
} from "./dashboard-quick-access.js";

import {
    getDashboardData
} from "./dashboard-service.js";

import { logout } from "./auth.js";


const stylesheet = document.createElement("link");

stylesheet.rel = "stylesheet";

stylesheet.href = new URL(
    "../css/dashboard-inbox.css",
    import.meta.url
).href;

document.head.append(stylesheet);


/* Formatting */

function getGreeting() {
    const hour = new Date().getHours();

    if (hour < 12) return "Good morning";
    if (hour < 18) return "Good afternoon";

    return "Good evening";
}


function getFormattedDate() {
    return new Intl.DateTimeFormat("en-US", {
        weekday: "long",
        month: "long",
        day: "numeric",
        year: "numeric"
    }).format(new Date());
}


function formatWorkingTime(seconds) {
    const value = Math.max(
        0,
        Number(seconds) || 0
    );

    const hours = Math.floor(value / 3600);

    const minutes = Math.floor(
        (value % 3600) / 60
    );

    return `${hours}h ${minutes}m`;
}


function formatCurrency(cents) {
    return new Intl.NumberFormat("en-US", {
        style: "currency",
        currency: "EUR"
    }).format(cents / 100);
}


/* Statistics Card */

function createStatCard(icon, label, page) {
    const card = document.createElement("article");

    card.className =
        "glass-card dashboard-stat-card";

    card.innerHTML = `
        <div class="stat-card-header">

            <div class="stat-icon">
                ${getIcon(icon)}
            </div>

            <button
                type="button"
                class="stat-open-button"
            >
                <svg viewBox="0 0 24 24"
                     fill="none"
                     stroke="currentColor"
                     stroke-width="1.8"
                     stroke-linecap="round"
                     stroke-linejoin="round">

                    <path d="M7 17 17 7M7 7h10v10"/>

                </svg>
            </button>

        </div>

        <h2 class="stat-label"></h2>

        <div class="stat-value"></div>

        <p class="stat-period"></p>

        <div class="stat-divider"></div>

        <div class="stat-detail-row">
            <span class="stat-detail-label"></span>
            <strong class="stat-detail-value"></strong>
        </div>

        <div class="work-status">
            <span class="work-status-dot"></span>
            <span class="work-status-text"></span>
        </div>
    `;

    card.querySelector(
        ".stat-label"
    ).textContent = label;

    const button = card.querySelector(
        ".stat-open-button"
    );

    button.setAttribute(
        "aria-label",
        `Open ${label}`
    );

    button.title = `Open ${label}`;

    button.addEventListener("click", () => {
        navigateTo(page);
    });

    return card;
}


/* Working Hours */

function renderWorkingHours(container, data) {
    const card = createStatCard(
        "time",
        "Working hours",
        "time"
    );

    card.querySelector(
        ".stat-value"
    ).textContent = formatWorkingTime(
        data.working_seconds
    );

    card.querySelector(
        ".stat-period"
    ).textContent = "This month";

    card.querySelector(
        ".stat-detail-label"
    ).textContent = "Total breaks";

    card.querySelector(
        ".stat-detail-value"
    ).textContent = formatWorkingTime(
        data.break_seconds
    );

    const statuses = {
        working: "Currently working",
        on_break: "On a break",
        not_working: "Not clocked in"
    };

    const status = Object.hasOwn(
        statuses,
        data.status
    ) ? data.status : "not_working";

    card.querySelector(
        ".work-status"
    ).dataset.status = status;

    card.querySelector(
        ".work-status-text"
    ).textContent = statuses[status];

    container.append(card);
}


/* Monthly Earnings */

function renderMonthlyEarnings(container, data) {
    const card = createStatCard(
        "earnings",
        "Monthly earnings",
        "earnings"
    );

    card.querySelector(
        ".stat-value"
    ).textContent = formatCurrency(
        data.gross_earnings_cents
    );

    card.querySelector(
        ".stat-period"
    ).textContent = "Estimated gross earnings";

    card.querySelector(
        ".stat-detail-label"
    ).textContent = "Hourly rate";

    card.querySelector(
        ".stat-detail-value"
    ).textContent = formatCurrency(
        data.hourly_wage_cents
    );

    card.querySelector(
        ".work-status-dot"
    ).remove();

    card.querySelector(
        ".work-status-text"
    ).textContent = "Before taxes";

    container.append(card);
}


/* Team Overview */

function renderTeamOverview(container, employees) {
    const card = createStatCard(
        "people",
        "Team overview",
        "people"
    );

    const online = employees.filter(
        employee => employee.status === "online"
    ).length;

    const offline = employees.filter(
        employee => employee.status === "offline"
    ).length;

    card.querySelector(
        ".stat-value"
    ).textContent = employees.length;

    card.querySelector(
        ".stat-period"
    ).textContent = "Company employees";

    card.querySelector(
        ".stat-detail-label"
    ).textContent = "Online";

    card.querySelector(
        ".stat-detail-value"
    ).textContent = online;

    card.querySelector(
        ".work-status-dot"
    ).remove();

    card.querySelector(
        ".work-status-text"
    ).textContent = `${offline} employees offline`;

    container.append(card);
}


/* Loading State */

function renderLoading(container) {
    const loading = document.createElement("div");

    loading.className =
        "glass-card dashboard-loading";

    loading.setAttribute("role", "status");

    loading.innerHTML = `
        <div class="dashboard-spinner"></div>
        <p>Loading your workspace...</p>
    `;

    container.append(loading);
}


/* Error State */

function renderError(container, retry) {
    const panel = document.createElement("div");

    panel.className =
        "glass-card dashboard-error";

    panel.setAttribute("role", "alert");

    panel.innerHTML = `
        <h2>Unable to load your workspace.</h2>

        <p>
            Please check your connection
            and try again.
        </p>

        <button type="button"
                class="dashboard-retry-button">
            Try again
        </button>
    `;

    panel.querySelector(
        ".dashboard-retry-button"
    ).addEventListener("click", retry);

    container.append(panel);
}


/* Main Dashboard */

export async function renderDashboard(
    content,
    user,
    permissions = []
) {
    const dashboard = document.createElement("section");

    dashboard.className = "dashboard";

    dashboard.innerHTML = `
        <div class="dashboard-welcome">

            <div class="welcome-eyebrow">
                YOUR WORKSPACE
            </div>

            <h1 class="welcome-heading">
                <span id="welcome-greeting"></span>
                <span id="welcome-name"></span>
            </h1>

            <p class="welcome-description">
                Here's what's happening in your
                workspace today.
            </p>

            <div class="welcome-date">

                <svg viewBox="0 0 24 24"
                     fill="none"
                     stroke="currentColor"
                     stroke-width="1.7"
                     stroke-linecap="round"
                     stroke-linejoin="round">

                    <rect x="3" y="5"
                          width="18" height="16"
                          rx="3"/>

                    <path d="M16 3v4M8 3v4M3 10h18"/>

                </svg>

                <span id="dashboard-date"></span>

            </div>

        </div>

        <div id="dashboard-overview"
             class="dashboard-overview">
        </div>

        <div id="dashboard-details"
             class="dashboard-details">
        </div>
    `;

    dashboard.querySelector(
        "#welcome-greeting"
    ).textContent = getGreeting() + ",";

    dashboard.querySelector(
        "#welcome-name"
    ).textContent =
        (user?.full_name || "Guest") + ".";

    dashboard.querySelector(
        "#dashboard-date"
    ).textContent = getFormattedDate();

    const overview = dashboard.querySelector(
        "#dashboard-overview"
    );

    const details = dashboard.querySelector(
        "#dashboard-details"
    );

    content.replaceChildren(dashboard);

    renderLoading(overview);

    try {
        const data = await getDashboardData();

        if (!dashboard.isConnected) {
            return;
        }

        overview.replaceChildren();

        renderWorkingHours(
            overview,
            data.workingHours
        );

        renderMonthlyEarnings(
            overview,
            data.earnings
        );

        renderTeamOverview(
            overview,
            data.employees
        );

        renderDashboardInbox(
            details,
            data.emails,
            data.unreadEmails
        );

        renderQuickAccess(
            details,
            permissions
        );

        renderRecentDocuments(details, data.recentDocuments);

        updateBadge("messages",
            data.unreadMessages
        );

        updateBadge(
            "inbox",
            data.unreadEmails
        );

    } catch (error) {
        if (!dashboard.isConnected) {
            return;
        }

        if (error.status === 401) {
            logout();
            return;
        }

        console.error(
            "Dashboard loading failed:",
            error
        );

        overview.replaceChildren();
        details.replaceChildren();

        renderError(overview, () => {
            renderDashboard(
                content,
                user,
                permissions
            );
        });
    }
}


