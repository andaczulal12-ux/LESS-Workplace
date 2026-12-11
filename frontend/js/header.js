import { renderAvatar } from "./avatar.js";

import {
    getIcon,
    navigateTo
} from "./navigation.js";


let searchShortcut = null;


export function renderHeader(
    user,
    permissions = []
) {
    const header = document.getElementById(
        "workspace-header"
    );

    header.innerHTML = `
        <div class="header-left">
    <button
        type="button"
        id="sidebar-toggle"
        class="sidebar-toggle"
        aria-label="Hide sidebar"
        aria-controls="sidebar"
        aria-expanded="true"
        title="Hide sidebar"
    >
        <svg viewBox="0 0 24 24" width="22" height="22"
             fill="none" stroke="currentColor"
             stroke-width="1.7" stroke-linecap="round"
             stroke-linejoin="round">
            <rect x="3" y="4" width="18" height="16" rx="3"/>
            <path d="M9 4v16"/>
        </svg>
    </button>
    <div id="header-lessie-slot"></div>
</div>

        <form class="header-search" id="header-search">

            ${getIcon("search")}

            <input
                type="search"
                placeholder="Search workspace..."
                aria-label="Search workspace"
                autocomplete="off"
            >

            <span class="search-shortcut">
                Ctrl K
            </span>

        </form>

        <div class="header-actions">

            <button
                type="button"
                class="header-icon-button"
                id="header-notifications"
                aria-label="Notifications"
            >
                ${getIcon("bell")}
            </button>

            <button
                type="button"
                class="header-profile-button" id="header-profile"
                aria-label="Open profile"
            >

                <span class="header-avatar"></span>

                <svg
                    viewBox="0 0 24 24"
                    width="16"
                    height="16"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="1.8"
                    stroke-linecap="round"
                >
                    <path d="m6 9 6 6 6-6"/>
                </svg>

            </button>

        </div>
    `;

    const avatar = header.querySelector(
        ".header-avatar"
    );

    renderAvatar(avatar, user);

    const layout = document.querySelector(".workspace-layout");
    const toggle = header.querySelector("#sidebar-toggle");
    const launcher = document.getElementById("lessie-launcher");
    const sidebarBottom = document.querySelector(".sidebar-bottom");
    const headerSlot = header.querySelector("#header-lessie-slot");

    function updateSidebar(collapsed) {
        layout.classList.toggle("sidebar-collapsed", collapsed);

        toggle.setAttribute("aria-expanded", String(!collapsed));
        toggle.setAttribute(
            "aria-label",
            collapsed ? "Show sidebar" : "Hide sidebar"
        );
        toggle.title = collapsed ? "Show sidebar" : "Hide sidebar";

        if (collapsed) {
            headerSlot.append(launcher);
        } else {
            sidebarBottom.append(launcher);
        }
    }

    toggle.addEventListener("click", () => {
        updateSidebar(
            !layout.classList.contains("sidebar-collapsed")
        );
    });

    updateSidebar(false);

    const profileButton = header.querySelector(
        ".header-profile-button"
    );

    profileButton.title =
        `${user.full_name} â€” ${user.position}`;

    profileButton.addEventListener(
        "click",
        () => navigateTo("profile")
    );


    const allowed = new Set(permissions);

    const notifications = header.querySelector(
        "#header-notifications"
    );

    notifications.hidden = !allowed.has(
        "view_department_emails"
    );

    notifications.addEventListener(
        "click",
        () => navigateTo("inbox")
    );


    const pages = [
        ["home", "dashboard", null],
        ["dashboard", "dashboard", null],
        ["people", "people", "view_employee_directory"],
        ["organization", "organization", "view_employee_directory"],
        ["messages", "messages", "send_messages"],
        ["inbox", "inbox", "view_department_emails"],
        ["time", "time", "view_own_work_hours"],
        ["earnings", "earnings", "view_own_earnings"],
        ["documents", "documents", "view_own_documents"],
        ["settings", "profile", "view_own_profile"],
        ["profile", "profile", "view_own_profile"],
        ["assistant", "assistant", "use_ai_assistant"],
        ["hr", "hr", "manage_employee_documents"],
        ["admin", "admin", "manage_users"]
    ].filter(
        page => !page[2] || allowed.has(page[2])
    );


    const searchForm = header.querySelector(
        ".header-search"
    );

    const searchInput = searchForm.querySelector(
        "input"
    );

    searchInput.addEventListener("input", () => {
        searchInput.setCustomValidity("");
    });

    searchForm.addEventListener(
        "submit",
        event => {
            event.preventDefault();

            const query = searchInput.value
                .trim()
                .toLowerCase();

            if (!query) return;

            const match =
                pages.find(page => page[0] === query) ||
                pages.find(page => page[0].startsWith(query));

            if (match) {
                navigateTo(match[1]);
                searchInput.value = "";
                searchInput.blur();

            } else {
                searchInput.setCustomValidity(
                    "No matching workspace page."
                );

                searchInput.reportValidity();
            }
        }
    );


    if (searchShortcut) {
        document.removeEventListener(
            "keydown",
            searchShortcut
        );
    }

    searchShortcut = event => {
        if (
            (event.ctrlKey || event.metaKey) &&
            event.key.toLowerCase() === "k" &&
            header.getClientRects().length > 0
        ) {
            event.preventDefault();
            searchInput.focus();
        }
    };

    document.addEventListener(
        "keydown",
        searchShortcut
    );
}

