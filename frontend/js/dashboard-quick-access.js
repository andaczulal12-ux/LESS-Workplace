
import {
    getIcon,
    navigateTo
} from "./navigation.js";


const QUICK_ACCESS_ITEMS = [
    {
        label: "People",
        icon: "people",
        page: "people",
        permission: "view_employee_directory"
    },
    {
        label: "Organization",
        icon: "organization",
        page: "organization",
        permission: "view_employee_directory"
    },
    {
        label: "Time",
        icon: "time",
        page: "time",
        permission: "view_own_work_hours"
    },
    {
        label: "Earnings",
        icon: "earnings",
        page: "earnings",
        permission: "view_own_earnings"
    },
    {
        label: "Documents",
        icon: "documents",
        page: "documents",
        permission: "view_own_documents"
    },
    {
        label: "Inbox",
        icon: "inbox",
        page: "inbox",
        permission: "view_department_emails"
    }
];


function createQuickAccessButton(item) {
    const button = document.createElement("button");

    button.type = "button";
    button.className = "quick-access-button";

    button.innerHTML = `
        <span class="quick-access-icon">
            ${getIcon(item.icon)}
        </span>

        <span class="quick-access-label"></span>
    `;

    button.querySelector(
        ".quick-access-label"
    ).textContent = item.label;

    button.setAttribute(
        "aria-label",
        `Open ${item.label}`
    );

    button.addEventListener("click", () => {
        navigateTo(item.page);
    });

    return button;
}


export function renderQuickAccess(
    container,
    permissions
) {
    const panel = document.createElement("article");

    panel.className =
        "glass-card dashboard-quick-access";

    panel.innerHTML = `
        <div class="quick-access-header">
            <h2>Quick access</h2>
        </div>

        <div class="quick-access-grid"></div>
    `;

    const grid = panel.querySelector(
        ".quick-access-grid"
    );

    const allowedPermissions = new Set(
        permissions
    );

    const availableItems = QUICK_ACCESS_ITEMS.filter(
        item => allowedPermissions.has(
            item.permission
        )
    );

    availableItems.forEach(item => {
        grid.append(
            createQuickAccessButton(item)
        );
    });

    if (availableItems.length === 0) {
        const empty = document.createElement("p");

        empty.className = "quick-access-empty";

        empty.textContent =
            "No shortcuts available.";

        grid.append(empty);
    }

    container.append(panel);
}
