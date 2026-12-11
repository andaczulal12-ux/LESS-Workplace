import {
    getWorkStatus,
    clockIn,
    clockOut,
    startBreak,
    endBreak,
    getDailyOverview,
    getMonthlyOverview,
    getWorkHistory,
    getSessionDetails
} from "./time-service.js";

import { getIcon } from "./navigation.js";
import { logout } from "./auth.js";


function formatDuration(seconds) {

    const total = Math.max(
        0,
        Math.floor(Number(seconds) || 0)
    );

    const hours = Math.floor(total / 3600);

    const minutes = Math.floor(
        (total % 3600) / 60
    );

    const remaining = total % 60;

    return [hours, minutes, remaining]
        .map(value => String(value).padStart(2, "0"))
        .join(":");
}


function formatShortDuration(seconds) {

    const total = Math.max(
        0,
        Math.floor(Number(seconds) || 0)
    );

    const hours = Math.floor(total / 3600);

    const minutes = Math.floor(
        (total % 3600) / 60
    );

    return `${hours}h ${minutes}m`;
}


function parseTimestamp(value) {

    if (!value) return null;

    let normalized = value.replace(" ", "T");

    if (!/(Z|[+-]\d{2}:\d{2})$/i.test(normalized)) {
        normalized += "Z";
    }

    const date = new Date(normalized);

    return Number.isNaN(date.getTime())
        ? null
        : date;
}


function formatTime(value) {

    const date = parseTimestamp(value);

    if (!date) return "--";

    return date.toLocaleTimeString("en-GB", {
        hour: "2-digit",
        minute: "2-digit",
        timeZone: "Europe/Berlin"
    });
}


function formatDate(value) {

    const date = parseTimestamp(value);

    if (!date) return "--";

    return date.toLocaleDateString("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        timeZone: "Europe/Berlin"
    });
}


export function renderTime(content, currentUser) {

    const page = document.createElement("section");

    page.className = "time-page";

    page.innerHTML = `
        <div class="time-page-heading">

            <div class="welcome-eyebrow">
                TIME & PRODUCTIVITY
            </div>

            <h1>Time Tracking</h1>

            <p>
                Manage your working hours and breaks.
            </p>

        </div>

        <div class="glass-card time-clock-card">

            <div class="time-status">

                <span class="time-status-dot"></span>

                <span class="time-status-label">
                    Loading...
                </span>

            </div>

            <div class="time-live-counter">
                --:--:--
            </div>

            <div class="time-clock-description">
                Connecting to workplace...
            </div>

            <div class="time-clock-actions">

                <button id="guide-clock-in"
                    type="button"
                    class="time-primary-button"
                    data-action="clock-in"
                    hidden
                >
                    Clock In
                </button>

                <button id="guide-start-break"
                    type="button"
                    class="time-secondary-button"
                    data-action="start-break"
                    hidden
                >
                    Start Break
                </button>

                <button id="guide-end-break"
                    type="button"
                    class="time-secondary-button"
                    data-action="end-break"
                    hidden
                >
                    End Break
                </button>

                <button id="guide-clock-out"
                    type="button"
                    class="time-primary-button"
                    data-action="clock-out"
                    hidden
                >
                    Clock Out
                </button>

            </div>

            <div
                class="time-error"
                role="alert"
                hidden
            ></div>

        </div>

        <div class="time-overview-grid">

            <div class="glass-card time-overview-card">

                <div class="time-overview-icon">
                    ${getIcon("time")}
                </div>

                <span>Working hours today</span>

                <strong data-value="today">--</strong>

            </div>

            <div class="glass-card time-overview-card">

                <div class="time-overview-icon">
                    ${getIcon("time")}
                </div>

                <span>Break time today</span>

                <strong data-value="break">--</strong>

            </div>

            <div class="glass-card time-overview-card">

                <div class="time-overview-icon">
                    ${getIcon("time")}
                </div>

                <span>Working hours this month</span>

                <strong data-value="month">--</strong>

            </div>

        </div>

        <div class="glass-card time-history-card">

            <div class="time-history-heading">

                <div>
                    <h2>Work History</h2>

                    <p>
                        Review your recorded working sessions.
                    </p>
                </div>

                <button
                    type="button"
                    class="time-refresh-button"
                >
                    Refresh
                </button>

            </div>

            <div class="time-table-wrapper">

                <table class="time-history-table">

                    <thead>
                        <tr>
                            <th>Date</th>
                            <th>Clock In</th>
                            <th>Clock Out</th>
                            <th>Break</th>
                            <th>Working Time</th>
                            <th>Status</th>
                        </tr>
                    </thead>

                    <tbody></tbody>

                </table>

            </div>

            <p class="time-history-empty" hidden></p>

            <button
                type="button"
                class="time-load-more"
                hidden
            >
                Load more
            </button>

        </div>
    `;


    const counter = page.querySelector(
        ".time-live-counter"
    );

    const statusLabel = page.querySelector(
        ".time-status-label"
    );

    const statusDot = page.querySelector(
        ".time-status-dot"
    );

    const description = page.querySelector(
        ".time-clock-description"
    );

    const errorBox = page.querySelector(
        ".time-error"
    );

    const historyBody = page.querySelector(
        ".time-history-table tbody"
    );

    const emptyHistory = page.querySelector(
        ".time-history-empty"
    );

    const loadMore = page.querySelector(
        ".time-load-more"
    );

    const buttons = Array.from(
        page.querySelectorAll("[data-action]")
    );


    let workStatus = null;

    let dailyOverview = null;

    let monthlyOverview = null;

    let baseWorkingSeconds = 0;

    let baseBreakSeconds = 0;

    let synchronizedAt = Date.now();

    let timer = null;

    let syncTimer = null;

    let busy = false;

    let syncing = false;

    let loadingHistory = false;

    let historyVersion = 0;

    let historyOffset = 0;

    const historyLimit = 20;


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


    function setBusy(value) {

        busy = value;

        buttons.forEach(button => {
            button.disabled = value;
        });
    }


    function setValue(name, value) {

        page.querySelector(
            `[data-value="${name}"]`
        ).textContent = value;
    }


    /* Live Timer */

    function updateLiveTimer() {

        if (!workStatus || !dailyOverview) return;

        const elapsed = Math.max(
            0,
            Math.floor(
                (Date.now() - synchronizedAt) / 1000
            )
        );

        let working = baseWorkingSeconds;

        let breaks = baseBreakSeconds;

        let monthlyWorking = Number(
            monthlyOverview?.working_seconds || 0
        );

        if (workStatus.status === "working") {

            working += elapsed;

            monthlyWorking += elapsed;
        }

        if (workStatus.status === "on_break") {

            breaks += elapsed;
        }

        counter.textContent = formatDuration(working);

        setValue(
            "today",
            formatShortDuration(working)
        );

        setValue(
            "break",
            formatShortDuration(breaks)
        );

        setValue(
            "month",
            formatShortDuration(monthlyWorking)
        );
    }


    /* Status & Action Buttons */

    function renderWorkStatus() {

        const status = workStatus?.status;

        const session = workStatus?.session;

        buttons.forEach(button => {
            button.hidden = true;
        });

        statusDot.dataset.status = status || "unknown";

        if (status === "working") {

            statusLabel.textContent =
                "Currently working";

            description.textContent =
                `Clocked in at ${formatTime(session?.clock_in)}`;

            page.querySelector(
                '[data-action="start-break"]'
            ).hidden = false;

            page.querySelector(
                '[data-action="clock-out"]'
            ).hidden = false;

        } else if (status === "on_break") {

            statusLabel.textContent =
                "Currently on break";

            description.textContent =
                `Break started at ${formatTime(
                    workStatus.active_break?.break_start
                )}`;

            page.querySelector(
                '[data-action="end-break"]'
            ).hidden = false;

            page.querySelector(
                '[data-action="clock-out"]'
            ).hidden = false;

        } else if (status === "not_working") {

            statusLabel.textContent =
                "Not working";

            description.textContent =
                "Clock in to start your working session.";

            page.querySelector(
                '[data-action="clock-in"]'
            ).hidden = false;

        } else {

            statusLabel.textContent =
                "Status unavailable";

            description.textContent =
                "Refresh to reconnect.";
        }

        updateLiveTimer();
    }


    /* Synchronize With Backend */

    async function synchronize() {

        if (syncing) return;

        syncing = true;

        try {

            const [status, daily, monthly] =
                await Promise.all([
                    getWorkStatus(),
                    getDailyOverview(),
                    getMonthlyOverview()
                ]);

            if (!page.isConnected) return;

            workStatus = status;

            dailyOverview = daily;

            monthlyOverview = monthly;

            baseWorkingSeconds = Number(
                daily.working_seconds || 0
            );

            baseBreakSeconds = Number(
                daily.break_seconds || 0
            );

            synchronizedAt = Date.now();

            renderWorkStatus();

        } finally {

            syncing = false;
        }
    }


    /* Work History */

    function createHistoryRow(session) {

        const row = document.createElement("tr");

        const values = [
            formatDate(session.clock_in),
            formatTime(session.clock_in),
            formatTime(session.clock_out),
            formatShortDuration(session.break_seconds),
            formatShortDuration(session.working_seconds)
        ];

        values.forEach(value => {

            const cell = document.createElement("td");

            cell.textContent = value;

            row.append(cell);
        });

        const statusCell = document.createElement("td");

        const badge = document.createElement("span");

        badge.className = "time-history-status";

        badge.dataset.status = session.status;

        const labels = {
            completed: "Completed",
            working: "Working",
            on_break: "On break"
        };

        badge.textContent =
            labels[session.status] || "Unknown";

        statusCell.append(badge);

        row.append(statusCell);

        return row;
    }


    async function loadHistory(append = false) {

        if (append && loadingHistory) return;

        const version = ++historyVersion;

        loadingHistory = true;

        loadMore.disabled = true;

        if (!append) {

            historyOffset = 0;

            historyBody.replaceChildren();

            emptyHistory.textContent =
                "Loading work history...";

            emptyHistory.hidden = false;
        }

        try {

            const response = await getWorkHistory(
                historyLimit,
                historyOffset
            );

            if (
                !page.isConnected ||
                version !== historyVersion
            ) {
                return;
            }

            const sessions = response.sessions;

            if (!Array.isArray(sessions)) {

                throw new Error(
                    "Unexpected work history response."
                );
            }

            if (!append) {
                historyBody.replaceChildren();
            }

            emptyHistory.hidden =
                sessions.length > 0 || append;

            emptyHistory.textContent =
                "No working sessions recorded yet.";

            sessions.forEach(session => {

                historyBody.append(
                    createHistoryRow(session)
                );
            });

            historyOffset += sessions.length;

            loadMore.hidden = !response.has_more;

        } catch (error) {

            if (version === historyVersion) {

                emptyHistory.hidden = false;

                emptyHistory.textContent =
                    "Unable to load work history.";

                handleError(error);
            }

        } finally {

            if (version === historyVersion) {

                loadingHistory = false;

                loadMore.disabled = false;
            }
        }
    }


    /* Clock In / Clock Out / Breaks */

    const actions = {
        "clock-in": clockIn,
        "clock-out": clockOut,
        "start-break": startBreak,
        "end-break": endBreak
    };


    buttons.forEach(button => {

        button.addEventListener("click", async () => {

            if (busy || syncing) return;

            const action = actions[
                button.dataset.action
            ];

            if (!action) return;

            setBusy(true);

            showError("");

            try {

                await action();

                await Promise.all([
                    synchronize(),
                    loadHistory()
                ]);

            } catch (error) {

                handleError(error);

                try {

                    await synchronize();

                } catch (syncError) {

                    handleError(syncError);
                }

            } finally {

                setBusy(false);
            }
        });
    });


    /* Refresh & Pagination */

    loadMore.addEventListener("click", () => {

        loadHistory(true);
    });


    page.querySelector(
        ".time-refresh-button"
    ).addEventListener("click", async () => {

        if (busy) return;

        showError("");

        try {

            await Promise.all([
                synchronize(),
                loadHistory()
            ]);

        } catch (error) {

            handleError(error);
        }
    });


    /* Initialize */

    async function initialize() {

        try {

            await Promise.all([
                synchronize(),
                loadHistory()
            ]);

        } catch (error) {

            handleError(error);
        }

        if (!page.isConnected) return;

        timer = setInterval(() => {

            if (!page.isConnected) {

                clearInterval(timer);

                clearInterval(syncTimer);

                return;
            }

            updateLiveTimer();

        }, 1000);


        syncTimer = setInterval(async () => {

            if (
                !page.isConnected ||
                document.hidden ||
                busy ||
                syncing
            ) {
                return;
            }

            try {

                await synchronize();

            } catch (error) {

                handleError(error);
            }

        }, 15000);
    }


    content.replaceChildren(page);

    initialize();
}
