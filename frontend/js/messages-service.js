import { api } from "./api.js";

function validateId(id) {
    if (!Number.isSafeInteger(id) || id <= 0) {
        throw new Error("Invalid ID.");
    }
}

export async function getConversations() {
    return api.get("/messages/conversations");
}

export async function getConversation(
    employeeId,
    limit = 50,
    beforeId = null
) {
    validateId(employeeId);

    const params = new URLSearchParams({
        limit: String(limit)
    });

    if (beforeId !== null) {
        validateId(beforeId);
        params.set("before_id", String(beforeId));
    }

    return api.get(
        `/messages/conversation/${employeeId}?${params}`
    );
}

export async function sendMessage(
    employeeId,
    content
) {
    validateId(employeeId);

    const message = content.trim();

    if (!message || message.length > 5000) {
        throw new Error("Invalid message.");
    }

    return api.post("/messages/send", {
        receiver_id: employeeId,
        content: message
    });
}

export async function sendAttachment(
    employeeId,
    file,
    content = ""
) {
    validateId(employeeId);

    if (!(file instanceof File)) {
        throw new Error("Invalid file.");
    }

    if (file.size === 0 || file.size > 10 * 1024 * 1024) {
        throw new Error("Maximum file size is 10 MB.");
    }

    const formData = new FormData();

    formData.append("receiver_id", String(employeeId));
    formData.append("content", content.trim());
    formData.append("file", file);

    return api.post("/messages/send-file", formData);
}

export async function markConversationRead(
    employeeId,
    messageId
) {
    validateId(employeeId);
    validateId(messageId);

    return api.post(
        `/messages/conversation/${employeeId}/read`,
        {
            up_to_id: messageId
        }
    );
}

export async function getUnreadMessages() {
    return api.get("/messages/unread");
}

export async function downloadAttachment(
    attachmentId,
    filename
) {
    validateId(attachmentId);

    const blob = await api.get(
        `/messages/attachments/${attachmentId}/download`
    );

    if (!(blob instanceof Blob)) {
        throw new Error("Invalid file response.");
    }

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = filename || "attachment";

    document.body.append(link);
    link.click();
    link.remove();

    setTimeout(() => {
        URL.revokeObjectURL(url);
    }, 1000);
}
