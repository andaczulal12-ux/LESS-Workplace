
import { navigateTo } from "./navigation.js";


function getInitials(name) {
    return String(name || "Unknown")
        .trim()
        .split(/\s+/)
        .slice(0, 2)
        .map(part => part.charAt(0).toUpperCase())
        .join("");
}


function formatEmailTime(value) {
    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "";
    }

    const today = new Date();

    if (date.toDateString() === today.toDateString()) {
        return new Intl.DateTimeFormat("en-GB", {
            hour: "2-digit",
            minute: "2-digit"
        }).format(date);
    }

    return new Intl.DateTimeFormat("en-US", {
        month: "short",
        day: "numeric"
    }).format(date);
}


function createEmailRow(email) {
    const row = document.createElement("button");

    row.type = "button";
    row.className = "dashboard-email-row";

    row.innerHTML = `
        <div class="email-avatar"></div>

        <div class="email-information">

            <div class="email-sender"></div>

            <div class="email-subject"></div>

            <div class="email-priority">

                <span class="priority-dot"></span>

                <span class="priority-label"></span>

            </div>

        </div>

        <div class="email-meta">

            <span class="email-time"></span>

            <span class="email-unread-dot"></span>

        </div>
    `;

    row.querySelector(
        ".email-avatar"
    ).textContent = getInitials(
        email.sender_name
    );

    row.querySelector(
        ".email-sender"
    ).textContent = email.sender_name;

    row.querySelector(
        ".email-subject"
    ).textContent = email.subject;

    const priorities = {
        urgent: "Urgent",
        high: "High",
        normal: "Normal",
        low: "Low",
        unclassified: "Unclassified"
    };

    const priority = Object.hasOwn(
        priorities,
        email.priority
    ) ? email.priority : "unclassified";

    row.querySelector(
        ".email-priority"
    ).dataset.priority = priority;

    row.querySelector(
        ".priority-label"
    ).textContent = priorities[priority];

    row.querySelector(
        ".email-time"
    ).textContent = formatEmailTime(
        email.received_at
    );

    row.querySelector(
        ".email-unread-dot"
    ).hidden = Boolean(email.is_read);

    row.classList.toggle(
        "unread",
        !email.is_read
    );

    row.addEventListener("click", () => {
        navigateTo("inbox");
    });

    return row;
}


export function renderDashboardInbox(
    container,
    emails,
    unreadCount
) {
    const panel = document.createElement("article");

    panel.className =
        "glass-card dashboard-inbox-card";

    panel.innerHTML = `
        <div class="dashboard-inbox-header">

            <div class="inbox-heading-group">

                <h2>Your inbox</h2>

                <span class="inbox-unread-count"></span>

            </div>

            <button
                type="button"
                class="inbox-view-all"
            >
                View all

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

        <div class="dashboard-email-list"></div>
    `;

    const count = Math.max(
        0,
        Number(unreadCount) || 0
    );

    panel.querySelector(
        ".inbox-unread-count"
    ).textContent = `${count} unread`;

    panel.querySelector(
        ".inbox-view-all"
    ).addEventListener("click", () => {
        navigateTo("inbox");
    });

    const list = panel.querySelector(
        ".dashboard-email-list"
    );

    if (emails.length === 0) {
        const empty = document.createElement("p");

        empty.className = "inbox-empty-state";

        empty.textContent =
            "You're all caught up.";

        list.append(empty);
    } else {
        emails.slice(0, 3).forEach(email => {
            list.append(createEmailRow(email));
        });
    }

    container.append(panel);
}
