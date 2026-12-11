import {
    getAdminUsers,
    filterAdminUsers,
    getAdminStatistics,
    canEditEmployee
} from "./admin-service.js";

import { openEmployeeForm } from "./admin-form.js";
import { renderAvatar } from "./avatar.js";


export async function renderAdmin(container) {

    container.innerHTML = `
        <section class="admin-page">

            <div class="admin-page-heading">

                <div>
                    <div class="welcome-eyebrow">
                        WORKPLACE ADMINISTRATION
                    </div>

                    <h1>User management</h1>

                    <p>Manage employees, roles and departments.</p>
                </div>

                <button class="admin-primary-button" id="admin-add-user">
                    + Add employee
                </button>

            </div>

            <div class="admin-statistics"></div>

            <article class="glass-card admin-users-card">

                <div class="admin-toolbar">

                    <h2>Employees</h2>

                    <input
                        id="admin-search"
                        type="search"
                        placeholder="Search employees..."
                        aria-label="Search employees"
                    >

                </div>

                <p class="admin-status" role="status"></p>

                <div class="admin-table-wrapper">

                    <table class="admin-user-table">

                        <thead>
                            <tr>
                                <th>Employee</th>
                                <th>Position</th>
                                <th>Department</th>
                                <th>Role</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody></tbody>

                    </table>

                </div>

            </article>

        </section>
    `;

    const page = container.querySelector(".admin-page");
    const table = page.querySelector("tbody");
    const search = page.querySelector("#admin-search");
    const status = page.querySelector(".admin-status");
    const addButton = page.querySelector("#admin-add-user");

    let users = [];

    function renderStatistics() {

        const stats = getAdminStatistics(users);

        const wrapper = page.querySelector(".admin-statistics");

        wrapper.replaceChildren();

        const items = [
            ["Total users", stats.total],
            ["Employees", stats.employees],
            ["Managers", stats.managers],
            ["Departments", stats.departments]
        ];

        for (const [label, value] of items) {

            const card = document.createElement("article");

            card.className = "glass-card admin-stat-card";

            const title = document.createElement("span");
            const number = document.createElement("strong");

            title.textContent = label;
            number.textContent = value;

            card.append(title, number);

            wrapper.append(card);
        }
    }


    function renderUsers() {

        const filtered = filterAdminUsers(
            users,
            search.value
        );

        table.replaceChildren();

        status.textContent =
            `${filtered.length} employees found`;

        for (const employee of filtered) {

            const row = document.createElement("tr");

            const person = document.createElement("td");

            const identity = document.createElement("div");
            identity.className = "admin-user-identity";

            const avatar = document.createElement("div");
            avatar.className = "admin-user-avatar";

            const information = document.createElement("div");

            const name = document.createElement("strong");
            name.textContent = employee.full_name;

            const email = document.createElement("small");
            email.textContent = employee.email;

            information.append(name, email);

            identity.append(avatar, information);

            person.append(identity);

            row.append(person);

            for (const value of [
                employee.position,
                employee.department,
                employee.role
            ]) {

                const cell = document.createElement("td");

                cell.textContent = value;

                row.append(cell);
            }

            const actions = document.createElement("td");

            if (canEditEmployee(employee)) {

                const edit = document.createElement("button");

                edit.type = "button";
                edit.className = "admin-edit-button";
                edit.textContent = "Edit";

                edit.setAttribute(
                    "aria-label",
                    `Edit ${employee.full_name}`
                );

                edit.addEventListener("click", () => {
                    openEmployeeForm(employee, loadUsers);
                });

                actions.append(edit);

            } else {

                const protectedLabel = document.createElement("span");

                protectedLabel.className = "admin-protected-label";
                protectedLabel.textContent = "Protected";

                actions.append(protectedLabel);
            }

            row.append(actions);

            table.append(row);

            renderAvatar(avatar, employee);
        }
    }


    async function loadUsers() {

        status.textContent = "Loading employees...";

        addButton.disabled = true;

        try {

            const response = await getAdminUsers();

            if (!page.isConnected) return;

            users = Array.isArray(response)
                ? response
                : response.users || [];

            renderStatistics();

            renderUsers();

            addButton.disabled = false;

        } catch (error) {

            status.textContent =
                error.message || "Unable to load employees.";
        }
    }


    search.addEventListener("input", renderUsers);

    addButton.addEventListener("click", () => {
        openEmployeeForm(null, loadUsers);
    });

    await loadUsers();
}
