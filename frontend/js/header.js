
import {
    getIcon,
    navigateTo
} from "./navigation.js";


let searchShortcut = null;


function getInitials(name) {
    return (name || "User")
        .trim()
        .split(/\s+/)
        .slice(0, 2)
        .map(part => part.charAt(0).toUpperCase())
        .join("");
}


export function renderHeader(
    user,
    permissions = []
) {
    const header = document.getElementById(
        "workspace-header"
    );

    header.innerHTML = `
        <div class="header-left"></div>

        <form class="header-search">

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
                class="header-profile-button"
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

    avatar.textContent = getInitials(
        user.full_name
    );

    const profileButton = header.querySelector(
        ".header-profile-button"
    );

    profileButton.title =
        `${user.full_name} — ${user.position}`;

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
