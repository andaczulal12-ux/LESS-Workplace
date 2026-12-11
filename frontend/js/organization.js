import { renderAvatar } from "./avatar.js";

import {
    getOrganization,
    buildOrganizationTree
} from "./organization-service.js";

import {
    getEmployeeProfile
} from "./people-service.js";

import {
    getIcon,
    navigateTo
} from "./navigation.js";

import { logout } from "./auth.js";


/* Employee Details */

async function showEmployeeDetails(
    employeeId,
    currentUser,
    page
) {
    try {
        const employee = await getEmployeeProfile(
            employeeId
        );

        if (!page.isConnected) return;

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

            <div class="organization-dialog-actions">

                <button
                    type="button"
                    class="organization-message-button"
                >
                    Send message
                </button>

            </div>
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
            ["Department", employee.department],
            ["Email address", employee.email],
            ["Account role", employee.role],
            ["Availability", employee.status]
        ];

        const container = dialog.querySelector(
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

            container.append(field);
        });

        const messageButton = dialog.querySelector(
            ".organization-message-button"
        );

        if (employee.id === currentUser.id) {

            messageButton.remove();

        } else {

            messageButton.addEventListener(
                "click",
                () => {

                    sessionStorage.setItem(
                        "less_selected_employee",
                        String(employee.id)
                    );

                    dialog.close();

                    navigateTo("messages");
                }
            );
        }

        dialog.querySelector(
            ".employee-dialog-close"
        ).addEventListener(
            "click",
            () => dialog.close()
        );

        dialog.addEventListener(
            "close",
            () => dialog.remove()
        );

        document.body.append(dialog);

        dialog.showModal();

    } catch (error) {

        if (error.status === 401) {
            logout();
            return;
        }

        alert("Unable to load employee details.");
    }
}


/* Organization Node */

function createOrganizationNode(
    employee,
    currentUser,
    page,
    level = 0
) {
    const node = document.createElement("li");

    node.className = "organization-node";

    const card = document.createElement("div");

    card.className =
        "glass-card organization-card";

    card.dataset.level = String(level);

    card.innerHTML = `
        <button
            type="button"
            class="organization-profile-button"
        >

            <div class="organization-avatar"></div>

            <h3 class="organization-name"></h3>

            <p class="organization-position"></p>

            <span class="organization-department"></span>

        </button>

        <div class="organization-card-footer"></div>
    `;

    renderAvatar(card.querySelector(
        ".organization-avatar"
    ), employee);

    card.querySelector(
        ".organization-name"
    ).textContent = employee.full_name;

    card.querySelector(
        ".organization-position"
    ).textContent = employee.position;

    card.querySelector(
        ".organization-department"
    ).textContent = employee.department;

    if (employee.id === currentUser.id) {
        card.classList.add("current-employee");
    }

    card.querySelector(
        ".organization-profile-button"
    ).addEventListener(
        "click",
        () => showEmployeeDetails(
            employee.id,
            currentUser,
            page
        )
    );

    node.append(card);

    const footer = card.querySelector(
        ".organization-card-footer"
    );

    if (!employee.children.length) {

        footer.remove();

        return node;
    }


    /* Recursive Children */

    const children = document.createElement("ul");

    children.className = "organization-children";

    employee.children.forEach(child => {

        children.append(
            createOrganizationNode(
                child,
                currentUser,
                page,
                level + 1
            )
        );
    });


    /* Expand / Collapse */

    const toggle = document.createElement("button");

    toggle.type = "button";

    toggle.className =
        "organization-toggle-button";

    toggle.setAttribute(
        "aria-expanded",
        "true"
    );

    const count = employee.children.length;

    const label = count === 1
        ? "1 direct report"
        : `${count} direct reports`;

    function updateToggle() {

        const expanded = !children.hidden;

        toggle.textContent = expanded
            ? `− ${label}`
            : `+ ${label}`;

        toggle.setAttribute(
            "aria-expanded",
            String(expanded)
        );
    }

    toggle.addEventListener("click", () => {

        children.hidden = !children.hidden;

        updateToggle();
    });

    updateToggle();

    footer.append(toggle);

    node.append(children);

    return node;
}


/* Organization Page */

export function renderOrganization(
    content,
    currentUser
) {
    const page = document.createElement("section");

    page.className = "organization-page";

    page.innerHTML = `
        <div class="organization-heading">

            <div class="welcome-eyebrow">
                YOUR ORGANIZATION
            </div>

            <h1>Organization</h1>

            <p>Explore your company's structure.</p>

        </div>

        <div class="organization-statistics"></div>

        <div class="glass-card organization-panel">

            <div class="organization-toolbar">

                <h2>Company structure</h2>

                <div class="organization-controls">

                    <button
                        type="button"
                        data-action="expand"
                    >
                        Expand all
                    </button>

                    <button
                        type="button"
                        data-action="collapse"
                    >
                        Collapse all
                    </button>

                    <button
                        type="button"
                        data-action="refresh"
                    >
                        Refresh
                    </button>

                </div>

            </div>

            <div class="organization-scroll">

                <div class="organization-tree"></div>

            </div>

        </div>
    `;

    const statistics = page.querySelector(
        ".organization-statistics"
    );

    const tree = page.querySelector(
        ".organization-tree"
    );

    let requestVersion = 0;


    /* Statistics */

    function openStatisticsDialog(label, employees, managers) {

        const dialog = document.createElement("dialog");

        dialog.className =
            "employee-profile-dialog organization-stat-dialog";

        dialog.innerHTML = `
            <div class="employee-dialog-header">
                <h2></h2>
                <button type="button"
                    class="employee-dialog-close"
                    aria-label="Close">×</button>
            </div>
            <div class="organization-detail-list"></div>
        `;

        dialog.querySelector("h2").textContent = label;
        dialog.setAttribute("aria-label", label);

        const list = dialog.querySelector(
            ".organization-detail-list"
        );

        function addEmployee(employee, parent) {

            const button = document.createElement("button");

            button.type = "button";
            button.className = "organization-detail-row";

            button.innerHTML = `
                <div class="organization-avatar"></div>
                <div class="organization-detail-info">
                    <strong></strong>
                    <small></small>
                </div>
                <span aria-hidden="true">›</span>
            `;

            renderAvatar(
                button.querySelector(".organization-avatar"),
                employee
            );

            button.querySelector("strong").textContent =
                employee.full_name;

            button.querySelector("small").textContent =
                employee.position;

            button.addEventListener("click", () => {

                dialog.close();

                showEmployeeDetails(
                    employee.id,
                    currentUser,
                    page
                );
            });

            parent.append(button);
        }

        if (label === "Departments") {

            const groups = new Map();

            employees.forEach(employee => {

                const department = employee.department;

                if (!groups.has(department)) {
                    groups.set(department, []);
                }

                groups.get(department).push(employee);
            });

            groups.forEach((members, department) => {

                const group = document.createElement("details");
                group.className = "organization-department-group";

                const heading = document.createElement("summary");

                heading.textContent =
                    `${department} (${members.length})`;

                group.append(heading);

                members.forEach(employee =>
                    addEmployee(employee, group)
                );

                list.append(group);
            });

        } else {

            const visible = label === "Leadership"
                ? employees.filter(employee =>
                    managers.has(employee.id)
                )
                : employees;

            visible.forEach(employee =>
                addEmployee(employee, list)
            );

            if (!visible.length) {
                list.textContent = "No employees found.";
            }
        }

        dialog.querySelector(
            ".employee-dialog-close"
        ).addEventListener("click", () => dialog.close());

        dialog.addEventListener(
            "close",
            () => dialog.remove()
        );

        document.body.append(dialog);
        dialog.showModal();
    }

    function renderStatistics(employees) {

        const managers = new Set(
            employees
                .map(employee => employee.manager_id)
                .filter(id => id !== null)
        );

        const departments = new Set(
            employees.map(
                employee => employee.department
            )
        );

        const items = [
            [
                "people",
                "Employees",
                employees.length
            ],
            [
                "organization",
                "Leadership",
                managers.size
            ],
            [
                "documents",
                "Departments",
                departments.size
            ]
        ];

        statistics.replaceChildren();

        items.forEach(([icon, label, value]) => {

            const card = document.createElement(
                "button"
            );

            card.className =
                "glass-card organization-stat";

            card.innerHTML = `
                <div class="organization-stat-icon">
                    ${getIcon(icon)}
                </div>

                <div>
                    <span></span>
                    <strong></strong>
                </div>
            `;

            card.querySelector(
                "span"
            ).textContent = label;

            card.querySelector(
                "strong"
            ).textContent = value;

            card.type = "button";

            card.setAttribute(
                "aria-label",
                `View ${label}: ${value}`
            );

            card.addEventListener("click", () => {
                openStatisticsDialog(
                    label,
                    employees,
                    managers
                );
            });

            statistics.append(card);
        });
    }


    /* Load Real Organization Data */

    async function loadOrganization() {

        const version = ++requestVersion;

        tree.textContent =
            "Loading organization...";

        statistics.replaceChildren();

        try {

            const employees =
                await getOrganization();

            if (
                !page.isConnected ||
                version !== requestVersion
            ) {
                return;
            }

            const roots =
                buildOrganizationTree(employees);

            renderStatistics(employees);

            tree.replaceChildren();

            if (!roots.length) {

                tree.textContent =
                    "No organization data available.";

                return;
            }

            const rootList = document.createElement(
                "ul"
            );

            rootList.className =
                "organization-roots";

            roots.forEach(employee => {

                rootList.append(
                    createOrganizationNode(
                        employee,
                        currentUser,
                        page
                    )
                );
            });

            tree.append(rootList);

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

            tree.textContent =
                "Unable to load organization. Please refresh.";

            console.error(
                "Organization loading failed:",
                error
            );
        }
    }


    /* Tree Controls */

    function setAllExpanded(expanded) {

        tree.querySelectorAll(
            ".organization-toggle-button"
        ).forEach(button => {

            const current =
                button.getAttribute(
                    "aria-expanded"
                ) === "true";

            if (current !== expanded) {
                button.click();
            }
        });
    }

    page.querySelector(
        '[data-action="expand"]'
    ).addEventListener(
        "click",
        () => setAllExpanded(true)
    );

    page.querySelector(
        '[data-action="collapse"]'
    ).addEventListener(
        "click",
        () => setAllExpanded(false)
    );

    page.querySelector(
        '[data-action="refresh"]'
    ).addEventListener(
        "click",
        loadOrganization
    );

    content.replaceChildren(page);

    loadOrganization();
}
