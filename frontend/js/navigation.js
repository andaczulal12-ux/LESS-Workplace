
// LESS - Navigation System

const ICONS = {
    home: `
        <path d="m3 10 9-7 9 7"/>
        <path d="M5 9v12h14V9"/>
        <path d="M9 21v-7h6v7"/>
    `,

    people: `
        <circle cx="9" cy="8" r="3"/>
        <path d="M3 21v-3a6 6 0 0 1 12 0v3"/>
        <path d="M16 5a3 3 0 0 1 0 6"/>
        <path d="M21 21v-3a6 6 0 0 0-4-5.7"/>
    `,

    organization: `
    <svg class="icon"
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.7"
        stroke-linecap="round"
        stroke-linejoin="round">
        <path d="M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18"/>
        <path d="M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-9a2 2 0 0 0-2-2h-2"/>
        <path d="M10 6h4M10 10h4M10 14h4M10 18h4"/>
    </svg>
`,

    messages: `
        <path d="M21 11a9 9 0 0 1-9 9H4l2-4a9 9 0 1 1 15-5Z"/>
        <path d="M8 10h8M8 14h5"/>
    `,

    inbox: `
        <rect x="3" y="5" width="18" height="14" rx="2"/>
        <path d="m3 7 9 6 9-6"/>
    `,

    time: `
        <circle cx="12" cy="12" r="9"/>
        <path d="M12 6v6l4 2"/>
    `,

    earnings: `
        <ellipse cx="9" cy="5" rx="6" ry="3"/>
        <path d="M3 5v4c0 1.7 2.7 3 6 3"/>
        <path d="M3 9v4c0 1.7 2.7 3 6 3"/>
        <path d="M3 13v4c0 1.7 2.7 3 6 3"/>
        <ellipse cx="16" cy="13" rx="5" ry="3"/>
        <path d="M11 13v5c0 1.7 2.2 3 5 3s5-1.3 5-3v-5"/>
    `,

    documents: `
        <path d="M6 3h8l5 5v13H6z"/>
        <path d="M14 3v6h5"/>
        <path d="M9 13h7M9 17h7"/>
    `,

    settings: `
        <circle cx="12" cy="12" r="3"/>
        <path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>
        <path d="m5 5 2 2m10 10 2 2"/>
        <path d="m19 5-2 2M7 17l-2 2"/>
        <circle cx="12" cy="12" r="7"/>
    `,

    help: `
        <circle cx="12" cy="12" r="9"/>
        <path d="M9 9a3 3 0 1 1 5 2.2c-2 1.3-2 2.3-2 3"/>
        <path d="M12 17h.01"/>
    `,

    hr: `
        <rect x="3" y="6" width="18" height="15" rx="2"/>
        <path d="M8 6V3h8v3M3 12h18"/>
        <path d="M10 12v2h4v-2"/>
    `,

    admin: `
        <path d="m12 3 8 3v6c0 5-4 8-8 10-4-2-8-5-8-10V6z"/>
        <path d="m9 12 2 2 4-4"/>
    `,

    search: `
        <circle cx="10.5" cy="10.5" r="6.5"/>
        <path d="m16 16 5 5"/>
    `,

    bell: `
        <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/>
        <path d="M10 21h4"/>
    `,

    sparkle: `
        <path d="M12 2 14.5 9.5 22 12 14.5 14.5 12 22 9.5 14.5 2 12 9.5 9.5Z"/>
    `
};


export function getIcon(name) {
    const content = ICONS[name] || "";

    return `
        <svg
            class="icon"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
        >
            ${content}
        </svg>
    `;
}


/* Main navigation */

const NAVIGATION_ITEMS = [
    {
        id: "dashboard",
        label: "Home",
        icon: "home",
        permission: "view_own_profile"
    },
    {
        id: "people",
        label: "People",
        icon: "people",
        permission: "view_employee_directory"
    },
    {
        id: "organization",
        label: "Organization",
        icon: "organization",
        permission: "view_employee_directory"
    },
    {
        id: "messages",
        label: "Messages",
        icon: "messages",
        permission: "send_messages",
        badge: true
    },
    {
        id: "inbox",
        label: "Inbox",
        icon: "inbox",
        permission: "view_department_emails",
        badge: true
    },
    {
        id: "time",
        label: "Time",
        icon: "time",
        permission: "view_own_work_hours"
    },
    {
        id: "earnings",
        label: "Earnings",
        icon: "earnings",
        permission: "view_own_earnings"
    },
    {
        id: "documents",
        label: "Documents",
        icon: "documents",
        permission: "view_own_documents"
    }
];


const MANAGEMENT_ITEMS = [
    {
        id: "hr",
        label: "HR Center",
        icon: "hr",
        permission: "manage_employee_documents"
    },
    {
        id: "admin",
        label: "Administration",
        icon: "admin",
        permission: "manage_users"
    }
];


const SECONDARY_ITEMS = [
    {
        id: "profile",
        label: "Settings",
        icon: "settings",
        permission: "view_own_profile"
    },
    {
        id: "assistant",
        label: "Help",
        icon: "help",
        permission: "use_ai_assistant"
    }
];


const ALL_ITEMS = [
    ...NAVIGATION_ITEMS,
    ...MANAGEMENT_ITEMS,
    ...SECONDARY_ITEMS
];


let availablePermissions = new Set();


/* Permission checks */

function canAccess(item) {
    return availablePermissions.has(
        item.permission
    );
}


/* Render a navigation link */

function createNavigationItem(item) {
    return `
        <a
            href="#${item.id}"
            id="nav-${item.id}"
            class="nav-item"
            data-page="${item.id}"
        >
            ${getIcon(item.icon)}

            <span class="nav-label">
                ${item.label}
            </span>

            ${
                item.badge
                    ? `
                        <span
                            class="notification-badge nav-badge"
                            id="badge-${item.id}"
                            hidden
                        ></span>
                    `
                    : ""
            }
        </a>
    `;
}


/* Render sidebar */

export function renderNavigation(permissions) {
    availablePermissions = new Set(permissions);

    const container = document.getElementById(
        "sidebar-navigation"
    );

    const mainItems = NAVIGATION_ITEMS
        .filter(canAccess)
        .map(createNavigationItem)
        .join("");

    const managementItems = MANAGEMENT_ITEMS
        .filter(canAccess)
        .map(createNavigationItem)
        .join("");

    const secondaryItems = SECONDARY_ITEMS
        .filter(canAccess)
        .map(createNavigationItem)
        .join("");

    container.innerHTML = `
        <div class="nav-group">
            ${mainItems}
        </div>

        ${
            managementItems
                ? `
                    <div class="nav-divider"></div>

                    <div class="nav-group">
                        ${managementItems}
                    </div>
                `
                : ""
        }

        <div class="nav-divider"></div>

        <div class="nav-group">
            ${secondaryItems}
        </div>
    `;
}


/* Validate requested page */

export function getPageFromHash() {
    const requestedPage =
        window.location.hash.slice(1) ||
        "dashboard";

    const item = ALL_ITEMS.find(
        item => item.id === requestedPage
    );

    if (!item || !canAccess(item)) {
        return "dashboard";
    }

    return requestedPage;
}


/* Highlight active page */

export function setActivePage(pageId) {
    document
        .querySelectorAll(".nav-item")
        .forEach(item => {
            const active =
                item.dataset.page === pageId;

            item.classList.toggle(
                "active",
                active
            );

            if (active) {
                item.setAttribute(
                    "aria-current",
                    "page"
                );
            } else {
                item.removeAttribute(
                    "aria-current"
                );
            }
        });
}


/* Navigation */

export function navigateTo(pageId) {
    const item = ALL_ITEMS.find(
        item => item.id === pageId
    );

    if (!item || !canAccess(item)) {
        return false;
    }

    window.location.hash = pageId;

    return true;
}


/* Notification badges */

export function updateBadge(pageId, count) {
    if (!["messages", "inbox"].includes(pageId)) {
        return;
    }

    const badge = document.getElementById(
        `badge-${pageId}`
    );

    if (!badge) {
        return;
    }

    const safeCount =
        Number.isSafeInteger(count) && count > 0
            ? count
            : 0;

    badge.hidden = safeCount === 0;

    badge.textContent =
        safeCount > 99
            ? "99+"
            : String(safeCount);
}
