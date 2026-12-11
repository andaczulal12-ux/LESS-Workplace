import { renderAvatar } from "./avatar.js";

import {
    getEmployees,
    getEmployeeProfile
} from "./people-service.js";

import {
    getIcon,
    navigateTo
} from "./navigation.js";

import { logout } from "./auth.js";


const DEPARTMENTS = [
    "",
    "IT",
    "Sales",
    "Human Resources",
    "Management"
];


/* Employee Profile */

async function openEmployeeProfile(employeeId, currentUser) {
    try {
        const employee = await getEmployeeProfile(
            employeeId
        );

        const dialog = document.createElement(
            "dialog"
        );

        dialog.className =
            "employee-profile-dialog";

        dialog.innerHTML = `
            <div class="employee-dialog-header">

                <h2>Employee profile</h2>

                <button
                    type="button"
                    class="employee-dialog-close"
                    aria-label="Close profile"
                >
                    ×
                </button>

            </div>

            <div class="employee-dialog-identity">

                <div class="employee-avatar"></div>

                <h3 class="employee-dialog-name"></h3>

                <p class="employee-dialog-position"></p>

            </div>

            <div class="employee-dialog-fields"></div>
        `;

        renderAvatar(dialog.querySelector(
            ".employee-avatar"
        ), employee);

        dialog.querySelector(
            ".employee-dialog-name"
        ).textContent = employee.full_name;

        dialog.querySelector(
            ".employee-dialog-position"
        ).textContent = employee.position;

        const fields = [
            ["Email address", employee.email],
            ["Department", employee.department],
            ["Account role", employee.role],
            ["Availability", employee.status]
        ];

        const fieldContainer = dialog.querySelector(
            ".employee-dialog-fields"
        );

        fields.forEach(([label, value]) => {
            const field = document.createElement(
                "div"
            );

            field.className =
                "employee-dialog-field";

            const title = document.createElement(
                "span"
            );

            title.textContent = label;

            const text = document.createElement(
                "strong"
            );

            text.textContent =
                value || "Not available";

            field.append(title, text);

            fieldContainer.append(field);
        });

        dialog.querySelector(
            ".employee-dialog-close"
        ).addEventListener("click", () => {
            dialog.close();
        });

        dialog.addEventListener("close", () => {
            dialog.remove();
        });

        if (employee.id !== currentUser.id) {

            const actions = document.createElement("div");
            actions.className = "employee-dialog-actions";

            const button = document.createElement("button");
            button.type = "button";
            button.className = "employee-dialog-message";

            button.innerHTML = getIcon("messages") +
                "<span>Send message</span>";

            button.addEventListener("click", () => {

                sessionStorage.setItem(
                    "less_selected_employee",
                    String(employee.id)
                );

                dialog.close();
                navigateTo("messages");
            });

            actions.append(button);
            dialog.append(actions);
        }

        document.body.append(dialog);

        dialog.showModal();

    } catch (error) {
        if (error.status === 401) {
            logout();
            return;
        }

        alert("Unable to load employee profile.");
    }
}


/* Employee Card */

function createEmployeeCard(
    employee,
    currentUser
) {
    const card = document.createElement("article");

    card.className =
        "glass-card employee-card";

    card.innerHTML = `
        <div class="employee-card-top">

            <div class="employee-avatar"></div>

            <div class="employee-status">

                <span class="employee-status-dot"></span>

                <span class="employee-status-text"></span>

            </div>

        </div>

        <div class="employee-card-identity">

            <h2 class="employee-name"></h2>

            <p class="employee-position"></p>

            <span class="employee-department"></span>

        </div>

        <div class="employee-card-divider"></div>

        <div class="employee-card-actions">

            <button
                type="button"
                class="employee-profile-button"
            >
                View profile
            </button>

            <button
                type="button"
                class="employee-message-button"
                aria-label="Send message"
            >
                ${getIcon("messages")}
            </button>

        </div>
    `;

    renderAvatar(card.querySelector(
        ".employee-avatar"
    ), employee);

    card.querySelector(
        ".employee-name"
    ).textContent = employee.full_name;

    card.querySelector(
        ".employee-position"
    ).textContent = employee.position;

    card.querySelector(
        ".employee-department"
    ).textContent = employee.department;

    const online = employee.status === "online";

    card.querySelector(
        ".employee-status"
    ).dataset.status = online
        ? "online"
        : "offline";

    card.querySelector(
        ".employee-status-text"
    ).textContent = online
        ? "Online"
        : "Offline";

    card.querySelector(
        ".employee-profile-button"
    ).addEventListener("click", () => {
        openEmployeeProfile(employee.id, currentUser);
    });

    const messageButton = card.querySelector(
        ".employee-message-button"
    );

    if (employee.id === currentUser.id) {
        messageButton.remove();

        const ownAccount = document.createElement(
            "span"
        );

        ownAccount.className = "employee-own-account";
        ownAccount.textContent = "You";

        card.querySelector(
            ".employee-card-actions"
        ).append(ownAccount);

    } else {
        messageButton.title =
            `Message ${employee.full_name}`;

        messageButton.addEventListener(
            "click",
            () => {
                sessionStorage.setItem(
                    "less_selected_employee",
                    String(employee.id)
                );

                navigateTo("messages");
            }
        );
    }

    return card;
}


/* People Directory */

export function renderPeople(
    content,
    currentUser
) {
    const page = document.createElement("section");

    page.className = "people-page";

    page.innerHTML = `
        <div class="people-heading">

            <div class="welcome-eyebrow">
                YOUR ORGANIZATION
            </div>

            <h1>People</h1>

            <p>Connect with your colleagues.</p>

        </div>

        <div class="glass-card people-toolbar">

            <div class="people-search">

                ${getIcon("search")}

                <input
                    type="search"
                    placeholder="Search by name, position or department..."
                    aria-label="Search employees"
                    autocomplete="off"
                >

            </div>

            <div class="people-filters"></div>

        </div>

        <div class="people-results-header">

            <span
                class="people-results-count"
                aria-live="polite"
            ></span>

            <button
                type="button"
                class="people-refresh-button"
            >
                Refresh
            </button>

        </div>

        <div class="people-grid"></div>
    `;

    const searchInput = page.querySelector(
        ".people-search input"
    );

    const filters = page.querySelector(
        ".people-filters"
    );

    const grid = page.querySelector(
        ".people-grid"
    );

    const resultCount = page.querySelector(
        ".people-results-count"
    );

    let selectedDepartment = "";
    let searchTimer = null;
    let requestVersion = 0;


    async function loadEmployees() {
        const version = ++requestVersion;

        grid.replaceChildren();

        const loading = document.createElement("p");

        loading.className = "people-state";

        loading.textContent =
            "Loading employees...";

        grid.append(loading);

        resultCount.textContent = "";

        try {
            const employees = await getEmployees({
                search: searchInput.value,
                department: selectedDepartment
            });

            if (
                !page.isConnected ||
                version !== requestVersion
            ) {
                return;
            }

            grid.replaceChildren();

            resultCount.textContent =
                `${employees.length} employees found`;

            if (!employees.length) {
                const empty = document.createElement(
                    "p"
                );

                empty.className = "people-state";

                empty.textContent =
                    "No matching employees found.";

                grid.append(empty);

                return;
            }

            employees.forEach(employee => {
                grid.append(
                    createEmployeeCard(
                        employee,
                        currentUser
                    )
                );
            });

        } catch (error) {
            if (
                !page.isConnected ||
                version !== requestVersion
            ) {
                return;
            }

            if (error.status === 401) {
                logout();
                return;
            }

            grid.replaceChildren();

            const message = document.createElement(
                "p"
            );

            message.className = "people-state";

            message.textContent =
                "Unable to load employees. Please refresh.";

            grid.append(message);
        }
    }


    DEPARTMENTS.forEach(department => {
        const button = document.createElement(
            "button"
        );

        button.type = "button";

        button.className = "people-filter-button";

        button.textContent =
            department || "All departments";

        button.classList.toggle(
            "active",
            department === selectedDepartment
        );

        button.setAttribute(
            "aria-pressed",
            String(department === selectedDepartment)
        );

        button.addEventListener("click", () => {
            selectedDepartment = department;

            filters.querySelectorAll(
                "button"
            ).forEach(item => {
                const active = item === button;

                item.classList.toggle(
                    "active",
                    active
                );

                item.setAttribute(
                    "aria-pressed",
                    String(active)
                );
            });

            clearTimeout(searchTimer);

            loadEmployees();
        });

        filters.append(button);
    });


    searchInput.addEventListener("input", () => {
        clearTimeout(searchTimer);

        requestVersion++;

        searchTimer = setTimeout(
            loadEmployees,
            300
        );
    });


    page.querySelector(
        ".people-refresh-button"
    ).addEventListener("click", () => {
        clearTimeout(searchTimer);
        loadEmployees();
    });


    content.replaceChildren(page);

    loadEmployees();
}
