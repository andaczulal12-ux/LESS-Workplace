import { api } from "./api.js";


export async function getHourlyRate() {

    return api.get("/earnings/hourly-rate");
}


export async function getDailyEarnings(date = null) {

    const params = new URLSearchParams();

    if (date) {
        params.set("selected_date", date);
    }

    const query = params.toString();

    return api.get(
        query
            ? `/earnings/daily?${query}`
            : "/earnings/daily"
    );
}


export async function getMonthlyEarnings(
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
        query
            ? `/earnings/monthly?${query}`
            : "/earnings/monthly"
    );
}


export async function getEarningsHistory(
    limit = 20,
    offset = 0
) {

    const params = new URLSearchParams({
        limit: String(limit),
        offset: String(offset)
    });

    return api.get(`/earnings/history?${params}`);
}


export function formatMoney(cents) {

    if (!Number.isSafeInteger(cents)) {
        return "--";
    }

    return new Intl.NumberFormat("en-IE", {
        style: "currency",
        currency: "EUR"
    }).format(cents / 100);
}


export function formatWorkingHours(seconds) {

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
