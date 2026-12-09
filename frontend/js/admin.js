import {
    getAdminUsers,
    filterAdminUsers,
    getAdminStatistics
} from "./admin-service.js";

import { getIcon } from "./navigation.js";
import { logout } from "./auth.js";


export function renderAdmin(content, currentUser) {

    const page = document.createElement("section");

    page.className = "admin-page";

    page.innerHTML = `
        <div class="admin-page-heading">

            <div class="welcome-eyebrow">
                SYSTEM ADMINISTRATION
            </div>

            <h1>Administration</h1>

            <p>
                Manage users, roles and workplace access.
            </p>

        </div>

        <div class="admin-overview-grid">

            <div class="glass-card admin-overview-card">

                <div class="admin-overview-icon">
                    ${getIcon("people")}
                </div>

                <span>Total users</span>

                <strong data-stat="users">--</strong>

            </div>

            <div class="glass-card admin-overview-card">

                <div class="admin-overview-icon">
                    ${getIcon("admin")}
                </div>

                <span>Assigned roles</span>

                <strong data-stat="roles">--</strong>

            </div>

            <div class="glass-card admin-overview-card">

                <div class="admin-overview-icon">
                    ${getIcon("organization")}
                </div>

                <span>Active departments</span>

                <strong data-stat="departments">--</strong>

            </div>

        </div>

        <div class="glass-card admin-main-card">

            <div class="admin-card-heading">

                <div>

                    <h2>User Management</h2>

                    <p>
                        View registered workplace accounts.
                    </p>

                </div>

                <button
                    type="button"
                    class="admin-refresh-button"
                >
                    Refresh
                </button>

            </div>

            <div class="admin-filters">

                <div class="admin-search">

                    ${getIcon("search")}

                    <input
                        type="search"
                        placeholder="Search users..."
                        aria-label="Search users"
                    >

                </div>

                <select
                    class="admin-role-filter"
                    aria-label="Filter by role"
                >
                    <option value="">All roles</option>
                </select>

                <select
                    class="admin-department-filter"
                    aria-label="Filter by department"
                >
                    <option value="">All departments</option>
                </select>

            </div>

            <div class="admin-result-count"></div>

            <div
                class="admin-error"
                role="alert"
                hidden
            ></div>

            <div class="admin-table-wrapper">

                <table class="admin-users-table">

                    <thead>

                        <tr>
                            <th>Employee</th>
                            <th>Department</th>
                            <th>Position</th>
                            <th>Role</th>
                            <th>Details</th>
                        </tr>

                    </thead>

                    <tbody></tbody>

                </table>

            </div>

            <div
                class="admin-empty-state"
                hidden
            >
                ${getIcon("people")}
                <h3>No matching users</h3>
                <p>Try a different search or filter.</p>
            </div>

        </div>

        <div class="glass-card admin-security-card">

            ${getIcon("admin")}

            <div>

                <h3>Role-based access control</h3>

                <p>
                    Administrative access is restricted
                    to authorized accounts. Personal
                    documents and earnings remain private.
                </p>

            </div>

        </div>

        <dialog class="admin-user-dialog">

            <div class="admin-dialog-content">

                <button
                    type="button"
                    class="admin-dialog-close"
                    aria-label="Close user details"
                >
                    &times;
                </button>

                <div class="admin-dialog-avatar"></div>

                <h2></h2>

                <p class="admin-dialog-position"></p>

                <div class="admin-dialog-fields"></div>

            </div>

        </dialog>
    `;


    const tableBody = page.querySelector("tbody");

    const searchInput = page.querySelector(
        ".admin-search input"
    );

    const roleFilter = page.querySelector(
        ".admin-role-filter"
    );

    const departmentFilter = page.querySelector(
        ".admin-department-filter"
    );

    const resultCount = page.querySelector(
        ".admin-result-count"
    );

    const errorBox = page.querySelector(
        ".admin-error"
    );

    const emptyState = page.querySelector(
        ".admin-empty-state"
    );

    const refreshButton = page.querySelector(
        ".admin-refresh-button"
    );

    const dialog = page.querySelector(
        ".admin-user-dialog"
    );


    let users = [];

    let loading = false;


    function getInitials(name) {

        return String(name || "")
            .trim()
            .split(/\s+/)
            .filter(Boolean)
            .slice(0, 2)
            .map(part => part[0].toUpperCase())
            .join("");
    }


    function showError(message) {

        errorBox.textContent = message;

        errorBox.hidden = !message;
    }


    function handleError(error) {

        if (!page.isConnected) return;

        if (error.status === 401) {

            logout();

            return;
        }

        showError(
            error.message || "Unable to load users."
        );
    }


    /* Statistics */

    function renderStatistics() {

        const stats = getAdminStatistics(users);

        page.querySelector(
            '[data-stat="users"]'
        ).textContent = stats.totalUsers;

        page.querySelector(
            '[data-stat="roles"]'
        ).textContent = stats.totalRoles;

        page.querySelector(
            '[data-stat="departments"]'
        ).textContent = stats.totalDepartments;
    }


    /* Filters */

    function populateFilter(select, values, label) {

        const previousValue = select.value;

        select.replaceChildren(
            new Option(label, "")
        );

        [...new Set(values)]
            .filter(Boolean)
            .sort()
            .forEach(value => {

                select.append(
                    new Option(value, value)
                );
            });

        if (
            Array.from(select.options).some(
                option => option.value === previousValue
            )
        ) {

            select.value = previousValue;
        }
    }


    function renderFilters() {

        populateFilter(

            roleFilter,

            users.map(user => user.role),

            "All roles"

        );

        populateFilter(

            departmentFilter,

            users.map(user => user.department),

            "All departments"

        );
    }


    /* User Details */

    function showUserDetails(user) {

        dialog.querySelector(
            ".admin-dialog-avatar"
        ).textContent =
            getInitials(user.full_name);

        dialog.querySelector("h2").textContent =
            user.full_name;

        dialog.querySelector(
            ".admin-dialog-position"
        ).textContent =
            user.position || "--";

        const fields = dialog.querySelector(
            ".admin-dialog-fields"
        );

        fields.replaceChildren();

        const details = [

            ["Employee ID", user.id],

            ["Full name", user.full_name],

            ["Email address", user.email],

            ["Department", user.department],

            ["Position", user.position],

            ["Account role", user.role]

        ];

        details.forEach(([label, value]) => {

            const field = document.createElement("div");

            field.className = "admin-dialog-field";

            const fieldLabel =
                document.createElement("span");

            fieldLabel.textContent = label;

            const fieldValue =
                document.createElement("strong");

            fieldValue.textContent = value ?? "--";

            field.append(fieldLabel, fieldValue);

            fields.append(field);
        });

        if (!dialog.open) {

            dialog.showModal();
        }
    }


    dialog.querySelector(
        ".admin-dialog-close"
    ).addEventListener("click", () => {

        dialog.close();
    });


    /* User Table */

    function createUserRow(user) {

        const row = document.createElement("tr");

        row.innerHTML = `
            <td>

                <div class="admin-user-identity">

                    <div class="admin-user-avatar"></div>

                    <div class="admin-user-information">

                        <strong></strong>

                        <span></span>

                    </div>

                </div>

            </td>

            <td class="admin-user-department"></td>

            <td class="admin-user-position"></td>

            <td>
                <span class="admin-role-badge"></span>
            </td>

            <td>

                <button
                    type="button"
                    class="admin-details-button"
                >
                    View details
                </button>

            </td>
        `;


        row.querySelector(
            ".admin-user-avatar"
        ).textContent =
            getInitials(user.full_name);

        row.querySelector(
            ".admin-user-information strong"
        ).textContent =
            user.full_name;

        row.querySelector(
            ".admin-user-information span"
        ).textContent =
            user.email;

        row.querySelector(
            ".admin-user-department"
        ).textContent =
            user.department || "--";

        row.querySelector(
            ".admin-user-position"
        ).textContent =
            user.position || "--";

        const roleBadge = row.querySelector(
            ".admin-role-badge"
        );

        roleBadge.textContent = user.role || "--";

        roleBadge.dataset.role =
            user.role || "Unknown";

        const detailsButton = row.querySelector(
            ".admin-details-button"
        );

        detailsButton.setAttribute(
            "aria-label",
            `View details for ${user.full_name}`
        );

        detailsButton.addEventListener(
            "click",
            () => showUserDetails(user)
        );

        return row;
    }


    function renderUsers() {

        const filteredUsers = filterAdminUsers(
            users,
            {

                search: searchInput.value,

                role: roleFilter.value,

                department: departmentFilter.value

            }
        );

        tableBody.replaceChildren();

        filteredUsers.forEach(user => {

            tableBody.append(
                createUserRow(user)
            );
        });

        resultCount.textContent =
            `${filteredUsers.length} of ${users.length} users`;

        emptyState.hidden =
            filteredUsers.length !== 0;
    }


    /* Load Users */

    async function loadUsers() {

        if (loading) return;

        loading = true;

        refreshButton.disabled = true;

        showError("");

        resultCount.textContent = "Loading users...";

        try {

            const response = await getAdminUsers();

            if (!page.isConnected) return;

            users = response;

            renderStatistics();

            renderFilters();

            renderUsers();

        } catch (error) {

            resultCount.textContent =
                "Unable to load users.";

            handleError(error);

        } finally {

            loading = false;

            refreshButton.disabled = false;
        }
    }


    /* Events */

    searchInput.addEventListener(
        "input",
        renderUsers
    );

    roleFilter.addEventListener(
        "change",
        renderUsers
    );

    departmentFilter.addEventListener(
        "change",
        renderUsers
    );

    refreshButton.addEventListener(
        "click",
        loadUsers
    );


    /* Initialize */

    content.replaceChildren(page);

    loadUsers();
}
