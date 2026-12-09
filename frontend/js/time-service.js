import { api } from "./api.js";

export async function getWorkStatus() {
    return api.get("/time/status");
}

export async function clockIn() {
    return api.post("/time/clock-in");
}

export async function clockOut() {
    return api.post("/time/clock-out");
}

export async function startBreak() {
    return api.post("/time/break/start");
}

export async function endBreak() {
    return api.post("/time/break/end");
}

export async function getDailyOverview(date = null) {
    const params = new URLSearchParams();

    if (date) {
        params.set("selected_date", date);
    }

    const query = params.toString();

    return api.get(
        query ? `/time/daily?${query}` : "/time/daily"
    );
}

export async function getMonthlyOverview(
    year = null,
    month = null
) {
    const params = new URLSearchParams();

    if (year !== null) {
        params.set("year", String(year));
    }

    if (month !== null) {
        params.set("month", String(month));
    }

    const query = params.toString();

    return api.get(
        query ? `/time/monthly?${query}` : "/time/monthly"
    );
}

export async function getWorkHistory(
    limit = 20,
    offset = 0
) {
    const params = new URLSearchParams({
        limit: String(limit),
        offset: String(offset)
    });

    return api.get(`/time/history?${params}`);
}

export async function getSessionDetails(sessionId) {
    if (!Number.isSafeInteger(sessionId) || sessionId <= 0) {
        throw new Error("Invalid session ID.");
    }

    return api.get(`/time/sessions/${sessionId}`);
}
