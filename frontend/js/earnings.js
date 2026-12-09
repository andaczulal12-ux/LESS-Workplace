import {
    getHourlyRate,
    getDailyEarnings,
    getMonthlyEarnings,
    getEarningsHistory,
    formatMoney,
    formatWorkingHours
} from "./earnings-service.js";

import { getIcon } from "./navigation.js";
import { logout } from "./auth.js";


function getCurrentMonth() {

    const parts = new Intl.DateTimeFormat("en-GB", {
        year: "numeric",
        month: "2-digit",
        timeZone: "Europe/Berlin"
    }).formatToParts(new Date());

    const year = parts.find(
        part => part.type === "year"
    ).value;

    const month = parts.find(
        part => part.type === "month"
    ).value;

    return `${year}-${month}`;
}


function formatDate(value) {

    if (!value) return "--";

    let normalized = value.replace(" ", "T");

    if (!/(Z|[+-]\d{2}:\d{2})$/i.test(normalized)) {
        normalized += "Z";
    }

    const date = new Date(normalized);

    if (Number.isNaN(date.getTime())) {
        return "--";
    }

    return date.toLocaleDateString("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        timeZone: "Europe/Berlin"
    });
}


export function renderEarnings(content, currentUser) {

    const page = document.createElement("section");

    page.className = "earnings-page";

    page.innerHTML = `
        <div class="earnings-page-heading">

            <div class="welcome-eyebrow">
                TIME & EARNINGS
            </div>

            <h1>Earnings</h1>

            <p>
                Track your working hours and estimated earnings.
            </p>

        </div>

        <div class="glass-card earnings-main-card">

            <div class="earnings-main-top">

                <div>
                    <span>Monthly gross earnings</span>

                    <h2 data-value="monthly-earnings">
                        --
                    </h2>
                </div>

                <input
                    type="month"
                    class="earnings-month-input"
                    aria-label="Select month"
                    min="1900-01"
                >

            </div>

            <p class="earnings-month-description">
                Loading earnings...
            </p>

            <div class="earnings-estimate-notice">

                <span>ⓘ</span>

                <p>
                    Estimated gross earnings before taxes
                    and deductions. Calculations use your
                    current hourly rate.
                </p>

            </div>

        </div>

        <div class="earnings-overview-grid">

            <div class="glass-card earnings-overview-card">

                <div class="earnings-overview-icon">
                    ${getIcon("earnings")}
                </div>

                <span>Hourly rate</span>

                <strong data-value="hourly-rate">
                    --
                </strong>

            </div>

            <div class="glass-card earnings-overview-card">

                <div class="earnings-overview-icon">
                    ${getIcon("earnings")}
                </div>

                <span>Today's earnings</span>

                <strong data-value="daily-earnings">
                    --
                </strong>

            </div>

            <div class="glass-card earnings-overview-card">

                <div class="earnings-overview-icon">
                    ${getIcon("time")}
                </div>

                <span>Selected month hours</span>

                <strong data-value="monthly-hours">
                    --
                </strong>

            </div>

        </div>

        <div
            class="earnings-error"
            role="alert"
            hidden
        ></div>

        <div class="glass-card earnings-history-card">

            <div class="earnings-history-heading">

                <div>

                    <h2>Earnings History</h2>

                    <p>
                        Estimated earnings across all
                        recorded working sessions.
                    </p>

                </div>

                <button
                    type="button"
                    class="earnings-refresh-button"
                >
                    Refresh
                </button>

            </div>

            <div class="earnings-table-wrapper">

                <table class="earnings-history-table">

                    <thead>

                        <tr>
                            <th>Date</th>
                            <th>Working Time</th>
                            <th>Hourly Rate</th>
                            <th>Gross Earnings</th>
                            <th>Status</th>
                        </tr>

                    </thead>

                    <tbody></tbody>

                </table>

            </div>

            <p class="earnings-history-empty" hidden></p>

            <button
                type="button"
                class="earnings-load-more"
                hidden
            >
                Load more
            </button>

        </div>
    `;


    const monthInput = page.querySelector(
        ".earnings-month-input"
    );

    const description = page.querySelector(
        ".earnings-month-description"
    );

    const historyBody = page.querySelector(
        ".earnings-history-table tbody"
    );

    const emptyHistory = page.querySelector(
        ".earnings-history-empty"
    );

    const loadMore = page.querySelector(
        ".earnings-load-more"
    );

    const errorBox = page.querySelector(
        ".earnings-error"
    );

    const refreshButton = page.querySelector(
        ".earnings-refresh-button"
    );


    monthInput.value = getCurrentMonth();

    monthInput.max = getCurrentMonth();

    let overviewVersion = 0;

    let historyVersion = 0;

    let historyOffset = 0;

    let loadingHistory = false;

    const historyLimit = 20;


    function setValue(name, value) {

        page.querySelector(
            `[data-value="${name}"]`
        ).textContent = value;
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
            error.message || "Unable to load earnings."
        );
    }


    /* Monthly and Daily Earnings */

    async function loadOverview() {

        const version = ++overviewVersion;

        const selectedMonth = monthInput.value;

        if (!selectedMonth) return;

        const [year, month] = selectedMonth
            .split("-")
            .map(Number);

        if (
            !Number.isInteger(year) ||
            year < 1900 ||
            year > 9998 ||
            !Number.isInteger(month) ||
            month < 1 ||
            month > 12
        ) {
            showError("Invalid month.");

            return;
        }

        setValue("monthly-earnings", "--");

        setValue("monthly-hours", "--");

        description.textContent =
            "Loading selected month...";

        try {

            const [rate, daily, monthly] =
                await Promise.all([

                    getHourlyRate(),

                    getDailyEarnings(),

                    getMonthlyEarnings(year, month)

                ]);

            if (
                !page.isConnected ||
                version !== overviewVersion
            ) {
                return;
            }

            setValue(
                "hourly-rate",
                formatMoney(rate.hourly_wage_cents)
            );

            setValue(
                "daily-earnings",
                formatMoney(daily.gross_earnings_cents)
            );

            setValue(
                "monthly-earnings",
                formatMoney(monthly.gross_earnings_cents)
            );

            setValue(
                "monthly-hours",
                formatWorkingHours(
                    monthly.working_seconds
                )
            );

            description.textContent =
                `Based on ${formatWorkingHours(
                    monthly.working_seconds
                )} of net working time.`;

        } catch (error) {

            if (version === overviewVersion) {

                description.textContent =
                    "Unable to load earnings.";

                handleError(error);
            }
        }
    }


    /* Earnings History */

    function createHistoryRow(session) {

        const row = document.createElement("tr");

        const values = [

            formatDate(session.clock_in),

            formatWorkingHours(
                session.working_seconds
            ),

            formatMoney(
                session.hourly_wage_cents
            ),

            formatMoney(
                session.gross_earnings_cents
            )

        ];

        values.forEach((value, index) => {

            const cell = document.createElement("td");

            cell.textContent = value;

            if (index === 3) {

                cell.className =
                    "earnings-history-amount";
            }

            row.append(cell);
        });

        const statusCell =
            document.createElement("td");

        const badge =
            document.createElement("span");

        badge.className =
            "earnings-session-status";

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

            loadMore.hidden = true;

            emptyHistory.textContent =
                "Loading earnings history...";

            emptyHistory.hidden = false;
        }

        try {

            const response = await getEarningsHistory(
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
                    "Unexpected earnings history response."
                );
            }

            if (!append) {

                historyBody.replaceChildren();
            }

            emptyHistory.hidden =
                sessions.length > 0 || append;

            emptyHistory.textContent =
                "No earnings recorded yet.";

            sessions.forEach(session => {

                historyBody.append(
                    createHistoryRow(session)
                );
            });

            historyOffset += sessions.length;

            loadMore.hidden = !response.has_more;

        } catch (error) {

            if (version === historyVersion) {

                if (!append) {

                    emptyHistory.hidden = false;

                    emptyHistory.textContent =
                        "Unable to load earnings history.";
                }

                handleError(error);
            }

        } finally {

            if (version === historyVersion) {

                loadingHistory = false;

                loadMore.disabled = false;
            }
        }
    }


    /* Month Selection */

    monthInput.addEventListener("change", () => {

        showError("");

        loadOverview();
    });


    /* Refresh */

    refreshButton.addEventListener("click", async () => {

        refreshButton.disabled = true;

        showError("");

        try {

            await Promise.all([

                loadOverview(),

                loadHistory()

            ]);

        } finally {

            refreshButton.disabled = false;
        }
    });


    /* Pagination */

    loadMore.addEventListener("click", () => {

        loadHistory(true);
    });


    /* Initialize */

    async function initialize() {

        await Promise.all([

            loadOverview(),

            loadHistory()

        ]);
    }


    content.replaceChildren(page);

    initialize();
}
