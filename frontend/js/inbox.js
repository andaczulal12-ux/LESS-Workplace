import {
    getEmails,
    getEmailDetails,
    getInboxStatistics,
    markEmailRead,
    markEmailUnread,
    updateEmailPriority,
    assignEmailDepartment,
    getAIStatus,
    processEmailWithAI,
    processPendingEmails
} from "./inbox-service.js";

import { getIcon, updateBadge } from "./navigation.js";
import { logout } from "./auth.js";


const PRIORITIES = [
    "unclassified",
    "low",
    "normal",
    "high",
    "urgent"
];


function capitalize(value) {
    if (!value) return "";

    return value.charAt(0).toUpperCase() +
        value.slice(1);
}


function formatDate(value) {
    if (!value) return "";

    const normalized = value.includes("T")
        ? value
        : value.replace(" ", "T") + "Z";

    const date = new Date(normalized);

    if (Number.isNaN(date.getTime())) {
        return "";
    }

    return date.toLocaleString("en-GB", {
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit"
    });
}


function createPriorityBadge(priority) {

    const badge = document.createElement("span");

    const safePriority = PRIORITIES.includes(priority)
        ? priority
        : "unclassified";

    badge.className =
        `inbox-priority priority-${safePriority}`;

    badge.textContent = capitalize(safePriority);

    return badge;
}


function createEmailCard(email, onSelect) {

    const card = document.createElement("button");

    card.type = "button";
    card.className = "inbox-email-card";

    card.classList.toggle(
        "unread",
        !email.is_read
    );

    card.innerHTML = `
        <div class="inbox-email-top">

            <div class="inbox-sender">
                <span class="inbox-unread-dot"></span>
                <strong></strong>
            </div>

            <time></time>

        </div>

        <h3></h3>

        <div class="inbox-email-summary"></div>

        <div class="inbox-email-bottom">

            <span class="inbox-department"></span>

            <span class="inbox-ai-indicator"></span>

        </div>

        <div class="inbox-hover-summary" hidden>
            <strong>AI Summary</strong>
            <p></p>
        </div>
    `;

    card.querySelector(
        ".inbox-sender strong"
    ).textContent = email.sender_name;

    card.querySelector(
        ".inbox-unread-dot"
    ).hidden = email.is_read;

    card.querySelector(
        "time"
    ).textContent = formatDate(email.received_at);

    card.querySelector(
        "h3"
    ).textContent = email.subject;

    card.querySelector(
        ".inbox-email-summary"
    ).textContent =
        email.ai_summary ||
        "AI summary not available yet.";

    card.querySelector(
        ".inbox-department"
    ).textContent =
        email.department || "Unassigned";

    card.querySelector(
        ".inbox-ai-indicator"
    ).textContent =
        email.ai_processed_at
            ? "AI analyzed"
            : "Not analyzed";

    card.querySelector(
        ".inbox-email-bottom"
    ).append(
        createPriorityBadge(email.priority)
    );

    if (email.ai_summary) {

        const tooltip = card.querySelector(
            ".inbox-hover-summary"
        );

        tooltip.querySelector("p").textContent =
            email.ai_summary;

        card.addEventListener("mouseenter", () => {
            tooltip.hidden = false;
        });

        card.addEventListener("mouseleave", () => {
            tooltip.hidden = true;
        });

        card.addEventListener("focus", () => {
            tooltip.hidden = false;
        });

        card.addEventListener("blur", () => {
            tooltip.hidden = true;
        });
    }

    card.addEventListener("click", () => {
        onSelect(email.id);
    });

    return card;
}


export function renderInbox(
    content,
    currentUser,
    permissions = []
) {

    const permissionSet = new Set(permissions);

    const isCEO = currentUser.role === "CEO";

    const canManagePriority =
        permissionSet.has("manage_email_priority");

    const canAssignDepartment =
        permissionSet.has("assign_email_department");

    const page = document.createElement("section");

    page.className = "inbox-page";

    page.innerHTML = `
        <div class="inbox-page-heading">

            <div class="welcome-eyebrow">
                CUSTOMER COMMUNICATION
            </div>

            <div class="inbox-title-row">

                <div>
                    <h1>Smart Inbox</h1>
                    <p>
                        Intelligent customer email management.
                    </p>
                </div>

                <div class="inbox-ai-controls" hidden>

                    <span class="inbox-ai-status"></span>

                    <button
                        type="button"
                        class="inbox-process-button"
                    >
                        Analyze pending emails
                    </button>

                </div>

            </div>

        </div>

        <div class="inbox-statistics"></div>

        <div class="glass-card inbox-layout">

            <section class="inbox-list-panel">

                <div class="inbox-toolbar">

                    <div class="inbox-search">

                        ${getIcon("search")}

                        <input
                            type="search"
                            placeholder="Search emails..."
                            aria-label="Search emails"
                        >

                    </div>

                    <div class="inbox-filters">

                        <select
                            class="inbox-priority-filter"
                            aria-label="Filter by priority"
                        >
                            <option value="">
                                All priorities
                            </option>
                            <option value="urgent">
                                Urgent
                            </option>
                            <option value="high">
                                High
                            </option>
                            <option value="normal">
                                Normal
                            </option>
                            <option value="low">
                                Low
                            </option>
                            <option value="unclassified">
                                Unclassified
                            </option>
                        </select>

                        <select
                            class="inbox-department-filter"
                            aria-label="Filter by department"
                            hidden
                        >
                            <option value="">
                                All departments
                            </option>
                        </select>

                        <label class="inbox-unread-filter">
                            <input type="checkbox">
                            Unread only
                        </label>

                        <button
                            type="button"
                            class="inbox-refresh-button"
                        >
                            Refresh
                        </button>

                    </div>

                </div>

                <div
                    class="inbox-email-list"
                    aria-label="Customer emails"
                ></div>

                <button
                    type="button"
                    class="inbox-load-more"
                    hidden
                >
                    Load more emails
                </button>

            </section>

            <section class="inbox-detail-panel">

                <div
                    class="inbox-error"
                    role="alert"
                    hidden
                ></div>

                <div class="inbox-email-detail">

                    <div class="inbox-empty-state">

                        ${getIcon("inbox")}

                        <h3>Select an email</h3>

                        <p>
                            Choose an email to view its
                            content and AI analysis.
                        </p>

                    </div>

                </div>

            </section>

        </div>
    `;

    const statistics = page.querySelector(
        ".inbox-statistics"
    );

    const emailList = page.querySelector(
        ".inbox-email-list"
    );

    const detail = page.querySelector(
        ".inbox-email-detail"
    );

    const searchInput = page.querySelector(
        ".inbox-search input"
    );

    const priorityFilter = page.querySelector(
        ".inbox-priority-filter"
    );

    const departmentFilter = page.querySelector(
        ".inbox-department-filter"
    );

    const unreadFilter = page.querySelector(
        ".inbox-unread-filter input"
    );

    const loadMore = page.querySelector(
        ".inbox-load-more"
    );

    const errorBox = page.querySelector(
        ".inbox-error"
    );

    const aiControls = page.querySelector(
        ".inbox-ai-controls"
    );

    const processButton = page.querySelector(
        ".inbox-process-button"
    );

    let departments = [];
    let selectedEmailId = null;
    let offset = 0;
    let listVersion = 0;
    let detailVersion = 0;
    let searchTimer = null;
    let loadingEmails = false;
    let aiConfigured = false;

    const pageSize = 20;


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
            error.message || "Unable to complete request."
        );
    }


    function renderStatistics(data) {

        statistics.replaceChildren();

        const unread =
            data.unread_emails ??
            data.unread_count ??
            data.unread ??
            0;

        const items = [
            {
                label: "Total emails",
                value: data.total_emails ?? data.total ?? 0,
                icon: "inbox"
            },
            {
                label: "Unread",
                value: unread,
                icon: "messages"
            },
            {
                label: "Urgent",
                value: data.urgent_emails ?? data.urgent ?? 0,
                icon: "bell"
            },
            {
                label: "AI analyzed",
                value: data.ai_processed_emails ?? data.ai_processed ?? 0,
                icon: "sparkle"
            }
        ];

        items.forEach(item => {

            const card = document.createElement("div");

            card.className =
                "glass-card inbox-stat-card";

            card.innerHTML = `
                <div class="inbox-stat-icon">
                    ${getIcon(item.icon)}
                </div>

                <span></span>

                <strong></strong>
            `;

            card.querySelector("span").textContent =
                item.label;

            card.querySelector("strong").textContent =
                item.value;

            statistics.append(card);
        });

        updateBadge("inbox", Number(unread));
    }


    async function refreshStatistics() {

        const data = await getInboxStatistics();

        if (!page.isConnected) return;

        renderStatistics(data);

        if (Array.isArray(data.departments)) {

            departments = data.departments
                .map(item => ({
                    id: Number(
                        item.id ?? item.department_id
                    ),
                    name:
                        item.name ??
                        item.department_name ??
                        item.department
                }))
                .filter(item =>
                    Number.isSafeInteger(item.id) &&
                    item.id > 0 &&
                    item.name
                );

            if (isCEO) {

                const previousValue =
                    departmentFilter.value;

                departmentFilter.replaceChildren(
                    new Option("All departments", "")
                );

                departments.forEach(department => {

                    departmentFilter.append(
                        new Option(
                            department.name,
                            String(department.id)
                        )
                    );
                });

                departmentFilter.value = previousValue;

                departmentFilter.hidden = false;
            }
        }
    }


    async function loadEmails(append = false) {

        if (append && loadingEmails) return;

        const version = ++listVersion;

        loadingEmails = true;
        loadMore.disabled = true;

        if (!append) {

            offset = 0;

            emailList.textContent =
                "Loading emails...";

            loadMore.hidden = true;
        }

        try {

            const response = await getEmails({

                search: searchInput.value.trim(),

                priority: priorityFilter.value,

                department_id:
                    departmentFilter.value || undefined,

                unread_only: unreadFilter.checked,

                limit: pageSize,

                offset
            });

            if (
                !page.isConnected ||
                version !== listVersion
            ) {
                return;
            }

            const emails = Array.isArray(response)
                ? response
                : response.emails;

            if (!Array.isArray(emails)) {
                throw new Error(
                    "Unexpected email response."
                );
            }

            if (!append) {
                emailList.replaceChildren();
            }

            if (!emails.length && !append) {

                emailList.textContent =
                    "No matching emails found.";
            }

            emails.forEach(email => {

                const card = createEmailCard(
                    email,
                    selectEmail
                );

                card.dataset.emailId = email.id;

                card.classList.toggle(
                    "active",
                    email.id === selectedEmailId
                );

                emailList.append(card);
            });

            offset += emails.length;

            loadMore.hidden = !response.has_more;

        } catch (error) {

            if (version === listVersion) {

                emailList.textContent =
                    "Unable to load emails.";

                handleError(error);
            }

        } finally {

            if (version === listVersion) {

                loadingEmails = false;
                loadMore.disabled = false;
            }
        }
    }


    function createActionButton(label, action) {

        const button = document.createElement("button");

        button.type = "button";
        button.className = "inbox-action-button";
        button.textContent = label;

        button.addEventListener("click", async () => {

            button.disabled = true;
            showError("");

            try {

                await action();

            } catch (error) {

                handleError(error);

            } finally {

                button.disabled = false;
            }
        });

        return button;
    }


    function renderEmailDetail(email) {

        detail.innerHTML = `
            <div class="inbox-detail-heading">

                <div class="inbox-detail-priority"></div>

                <h2></h2>

                <div class="inbox-detail-sender">
                    <strong></strong>
                    <span></span>
                    <time></time>
                </div>

            </div>

            <div class="inbox-ai-summary-card">

                <div class="inbox-ai-summary-title">

                    ${getIcon("sparkle")}

                    <strong>AI Summary</strong>

                </div>

                <p></p>

            </div>

            <div class="inbox-detail-body"></div>

            <div class="inbox-detail-actions"></div>

            <div class="inbox-management-controls"></div>
        `;

        detail.querySelector(
            "h2"
        ).textContent = email.subject;

        detail.querySelector(
            ".inbox-detail-priority"
        ).append(
            createPriorityBadge(email.priority)
        );

        detail.querySelector(
            ".inbox-detail-sender strong"
        ).textContent = email.sender_name;

        detail.querySelector(
            ".inbox-detail-sender span"
        ).textContent = email.sender_email;

        detail.querySelector(
            ".inbox-detail-sender time"
        ).textContent = formatDate(email.received_at);

        detail.querySelector(
            ".inbox-ai-summary-card p"
        ).textContent =
            email.ai_summary ||
            "This email has not been analyzed yet.";

        detail.querySelector(
            ".inbox-detail-body"
        ).textContent = email.body || "";

        const actions = detail.querySelector(
            ".inbox-detail-actions"
        );

        actions.append(
            createActionButton(
                "Mark as unread",
                async () => {

                    await markEmailUnread(email.id);

                    if (selectedEmailId === email.id) {

                        selectedEmailId = null;
                        detailVersion++;

                        detail.textContent =
                            "Select an email to continue.";
                    }

                    await Promise.all([
                        loadEmails(),
                        refreshStatistics()
                    ]);
                }
            )
        );

        if (isCEO) {

            const analyzeButton = createActionButton(
                "Analyze with AI",
                async () => {

                    await processEmailWithAI(email.id);

                    if (selectedEmailId === email.id) {
                        await selectEmail(email.id);
                    }

                    await Promise.all([
                        loadEmails(),
                        refreshStatistics()
                    ]);
                }
            );

            analyzeButton.disabled = !aiConfigured;

            actions.append(analyzeButton);
        }

        const management = detail.querySelector(
            ".inbox-management-controls"
        );

        if (canManagePriority) {

            const label = document.createElement("label");

            label.textContent = "Priority";

            const select = document.createElement("select");

            PRIORITIES.forEach(priority => {

                select.append(
                    new Option(
                        capitalize(priority),
                        priority
                    )
                );
            });

            select.value = email.priority;

            label.append(select);

            management.append(label);

            management.append(
                createActionButton(
                    "Save priority",
                    async () => {

                        await updateEmailPriority(
                            email.id,
                            select.value
                        );

                        if (selectedEmailId === email.id) {
                            await selectEmail(email.id);
                        }

                        await Promise.all([
                            loadEmails(),
                            refreshStatistics()
                        ]);
                    }
                )
            );
        }

        if (canAssignDepartment && departments.length) {

            const label = document.createElement("label");

            label.textContent = "Department";

            const select = document.createElement("select");

            select.append(
                new Option("Unassigned", "")
            );

            departments.forEach(department => {

                select.append(
                    new Option(
                        department.name,
                        String(department.id)
                    )
                );
            });

            select.value =
                email.department_id == null
                    ? ""
                    : String(email.department_id);

            label.append(select);

            management.append(label);

            management.append(
                createActionButton(
                    "Assign department",
                    async () => {

                        const departmentId =
                            select.value === ""
                                ? null
                                : Number(select.value);

                        await assignEmailDepartment(
                            email.id,
                            departmentId
                        );

                        if (selectedEmailId === email.id) {
                            await selectEmail(email.id);
                        }

                        await Promise.all([
                            loadEmails(),
                            refreshStatistics()
                        ]);
                    }
                )
            );
        }
    }


    async function selectEmail(emailId) {

        selectedEmailId = emailId;

        const version = ++detailVersion;

        showError("");

        detail.textContent = "Loading email...";

        emailList.querySelectorAll(
            ".inbox-email-card"
        ).forEach(card => {

            card.classList.toggle(
                "active",
                Number(card.dataset.emailId) === emailId
            );
        });

        try {

            const email = await getEmailDetails(emailId);

            if (
                !page.isConnected ||
                version !== detailVersion
            ) {
                return;
            }

            renderEmailDetail(email);

            if (!email.is_read) {

                await markEmailRead(emailId);

                if (
                    !page.isConnected ||
                    version !== detailVersion
                ) {
                    return;
                }

                await Promise.all([
                    loadEmails(),
                    refreshStatistics()
                ]);
            }

        } catch (error) {

            if (version === detailVersion) {

                detail.textContent =
                    "Unable to open email.";

                handleError(error);
            }
        }
    }


    async function initializeAI() {

        if (!isCEO) return;

        aiControls.hidden = false;

        processButton.disabled = true;

        const status = aiControls.querySelector(
            ".inbox-ai-status"
        );

        try {

            const response = await getAIStatus();

            if (!page.isConnected) return;

            aiConfigured = response.configured === true;

            status.textContent = aiConfigured
                ? "AI available"
                : "AI not configured";

            processButton.disabled = !aiConfigured;

        } catch (error) {

            status.textContent = "AI unavailable";

            handleError(error);
        }
    }


    processButton.addEventListener("click", async () => {

        processButton.disabled = true;

        processButton.textContent = "Analyzing...";

        showError("");

        try {

            await processPendingEmails(5);

            await Promise.all([
                loadEmails(),
                refreshStatistics()
            ]);

            if (selectedEmailId !== null) {

                await selectEmail(selectedEmailId);
            }

        } catch (error) {

            handleError(error);

        } finally {

            processButton.disabled = !aiConfigured;

            processButton.textContent =
                "Analyze pending emails";
        }
    });


    searchInput.addEventListener("input", () => {

        clearTimeout(searchTimer);

        searchTimer = setTimeout(() => {

            if (page.isConnected) {
                loadEmails();
            }

        }, 300);
    });

    priorityFilter.addEventListener("change", () => {
        loadEmails();
    });

    departmentFilter.addEventListener("change", () => {
        loadEmails();
    });

    unreadFilter.addEventListener("change", () => {
        loadEmails();
    });

    loadMore.addEventListener("click", () => {
        loadEmails(true);
    });

    page.querySelector(
        ".inbox-refresh-button"
    ).addEventListener("click", async () => {

        try {

            await Promise.all([
                loadEmails(),
                refreshStatistics()
            ]);

        } catch (error) {

            handleError(error);
        }
    });


    async function initialize() {

        try {

            await Promise.all([
                refreshStatistics(),
                loadEmails(),
                initializeAI()
            ]);

        } catch (error) {

            handleError(error);
        }
    }

    content.replaceChildren(page);

    initialize();
}
