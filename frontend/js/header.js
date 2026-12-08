
import { navigateTo } from "./navigation.js";

const SEARCH_PAGES = {
    home: "dashboard",
    dashboard: "dashboard",
    people: "people",
    organization: "organization",
    messages: "messages",
    inbox: "inbox",
    time: "time",
    earnings: "earnings",
    documents: "documents",
    settings: "profile",
    profile: "profile",
    help: "assistant"
};

export function renderHeader() {
    const main = document.querySelector(".workspace-main");

    if (!main) return;

    let header = document.querySelector(".workspace-header");

    if (!header) {
        header = document.createElement("header");
        header.className = "workspace-header";
        main.prepend(header);
    }

    header.innerHTML = `
        <form class="header-search" id="header-search-form">

            <svg viewBox="0 0 24 24" fill="none"
                 stroke="currentColor" stroke-width="2">
                <circle cx="10.5" cy="10.5" r="7"/>
                <path d="m16 16 5 5"/>
            </svg>

            <input
                id="workspace-search"
                type="search"
                placeholder="Search in LESS..."
                aria-label="Search workspace pages"
                autocomplete="off"
            >

            <span class="search-shortcut">Ctrl K</span>

        </form>

        <div class="header-actions">

            <button
                class="header-icon-button"
                id="notification-button"
                aria-label="Open inbox"
                type="button"
            >
                <svg viewBox="0 0 24 24" fill="none"
                     stroke="currentColor" stroke-width="1.8"
                     stroke-linecap="round"
                     stroke-linejoin="round">
                    <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/>
                    <path d="M10 21h4"/>
                </svg>

                <span class="notification-dot" hidden></span>
            </button>

            <button
                class="header-profile"
                id="header-profile-button"
                aria-label="Open profile settings"
                type="button"
            >
                <span class="profile-avatar">ZY</span>

                <svg viewBox="0 0 24 24" fill="none"
                     stroke="currentColor" stroke-width="2">
                    <path d="m6 9 6 6 6-6"/>
                </svg>
            </button>

        </div>
    `;

    const searchInput =
        document.getElementById("workspace-search");

    document.getElementById("header-search-form")
        .addEventListener("submit", (event) => {
            event.preventDefault();

            const query = searchInput.value
                .trim()
                .toLowerCase();

            if (!query) return;

            const match = Object.keys(SEARCH_PAGES)
                .find(key => key === query)
                || Object.keys(SEARCH_PAGES)
                .find(key => key.startsWith(query));

            if (match) {
                navigateTo(SEARCH_PAGES[match]);
                searchInput.value = "";
            } else {
                searchInput.setCustomValidity(
                    "No matching workspace page."
                );
                searchInput.reportValidity();
            }
        });

    searchInput.addEventListener("input", () => {
        searchInput.setCustomValidity("");
    });

    document.getElementById("notification-button")
        .addEventListener("click", () => {
            navigateTo("inbox");
        });

    document.getElementById("header-profile-button")
        .addEventListener("click", () => {
            navigateTo("profile");
        });

    document.addEventListener("keydown", (event) => {
        if (
            (event.ctrlKey || event.metaKey)
            && event.key.toLowerCase() === "k"
        ) {
            event.preventDefault();
            searchInput.focus();
        }
    });
}
