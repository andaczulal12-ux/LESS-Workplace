import { api } from "./api.js";

function validateId(id) {
    if (!Number.isSafeInteger(id) || id <= 0) {
        throw new Error("Invalid email ID.");
    }
}

export async function getEmails(filters = {}) {
    const params = new URLSearchParams();

    for (const key of [
        "search",
        "department_id",
        "priority",
        "status",
        "unread_only",
        "unassigned_only",
        "limit",
        "offset"
    ]) {
        const value = filters[key];

        if (
            value !== undefined &&
            value !== null &&
            value !== ""
        ) {
            params.set(key, String(value));
        }
    }

    const query = params.toString();

    return api.get(
        query ? `/inbox?${query}` : "/inbox"
    );
}

export async function getEmailDetails(emailId) {
    validateId(emailId);

    return api.get(`/inbox/${emailId}`);
}

export async function getInboxStatistics() {
    return api.get("/inbox/statistics");
}

export async function markEmailRead(emailId) {
    validateId(emailId);

    return api.post(`/inbox/${emailId}/read`);
}

export async function markEmailUnread(emailId) {
    validateId(emailId);

    return api.post(`/inbox/${emailId}/unread`);
}

export async function updateEmailPriority(
    emailId,
    priority
) {
    validateId(emailId);

    const allowed = [
        "low",
        "normal",
        "high",
        "urgent",
        "unclassified"
    ];

    if (!allowed.includes(priority)) {
        throw new Error("Invalid priority.");
    }

    return api.patch(
        `/inbox/${emailId}/priority`,
        { priority }
    );
}

export async function assignEmailDepartment(
    emailId,
    departmentId
) {
    validateId(emailId);

    return api.patch(
        `/inbox/${emailId}/department`,
        { department_id: departmentId }
    );
}

export async function getAIStatus() {
    return api.get("/ai/status");
}

export async function processEmailWithAI(emailId) {
    validateId(emailId);

    return api.post(
        `/ai/emails/${emailId}/process`
    );
}

export async function processPendingEmails(limit = 5) {
    return api.post(
        `/ai/emails/process-pending?limit=${limit}`
    );
}
