import { askAssistant } from "./assistant-service.js";

export async function askWithTimeout(text, timeout = 40000) {

    let timer;

    try {

        return await Promise.race([
            askAssistant(text),

            new Promise((_, reject) => {
                timer = setTimeout(() => {
                    reject(new Error("AI_TIMEOUT"));
                }, timeout);
            })
        ]);

    } finally {

        clearTimeout(timer);
    }
}

export function getAssistantErrorMessage(error) {

    if (error.message === "AI_TIMEOUT") {
        return "Lessie took too long to respond. Please try again.";
    }

    switch (error.status) {

        case 401:
            return "Your session has expired. Please sign in again.";

        case 403:
            return "You do not have access to this feature.";

        case 429:
            return "Too many requests. Please try again later.";

        case 502:
            return "The AI provider could not complete your request.";

        case 503:
            return "The AI service is currently unavailable.";

        default:
            return "Lessie could not complete your request. Please try again.";
    }
}
