import { api } from "./api.js";

import {
    downloadDocument
} from "./documents-service.js";


const ALLOWED_TARGETS = new Set([

    "dashboard",
    "people",
    "organization",
    "messages",
    "inbox",
    "time",
    "documents",
    "profile"

]);


export async function askAssistant(message) {

    const text = String(message || "").trim();

    if (!text) {
        throw new Error("Please enter a message.");
    }

    if (text.length > 2000) {
        throw new Error(
            "Messages cannot exceed 2000 characters."
        );
    }

    const response = await api.post(
        "/assistant/ask",
        {
            message: text
        }
    );

    if (
        !response ||
        typeof response.message !== "string"
    ) {
        throw new Error(
            "Unexpected assistant response."
        );
    }

    return response;
}


export async function getAssistantStatus() {

    const response = await api.get("/ai/status");

    return {

        configured: response.configured === true,

        model: response.model || null

    };
}


export function getSafeNavigationTarget(target) {

    if (typeof target !== "string") {
        return null;
    }

    const normalized = target
        .trim()
        .replace(/^nav-/, "")
        .replace(/^\/+/, "")
        .replace(/^#/, "");

    return ALLOWED_TARGETS.has(normalized)
        ? normalized
        : null;
}


export async function downloadAssistantDocument(
    documentId,
    filename
) {

    const id = Number(documentId);

    if (!Number.isSafeInteger(id) || id <= 0) {

        throw new Error("Invalid document ID.");
    }

    return downloadDocument(
        id,
        filename || "document.pdf"
    );
}


export const SUGGESTED_PROMPTS = [

    {
        icon: "documents",
        title: "Find a document",
        message: "Find my employment contract."
    },

    {
        icon: "people",
        title: "Find a colleague",
        message: "Who works in the IT department?"
    },

    {
        icon: "time",
        title: "Working hours",
        message: "How many hours have I worked this month?"
    },

    {
        icon: "earnings",
        title: "My earnings",
        message: "How much have I earned this month?"
    },

    {
        icon: "inbox",
        title: "Navigate workplace",
        message: "Take me to my inbox."
    },

    {
        icon: "help",
        title: "Get help",
        message: "What can you help me with?"
    }

];
