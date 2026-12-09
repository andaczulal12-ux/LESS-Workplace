
const API_BASE_URL = window.location.origin;

const TOKEN_KEY = "less_access_token";


export function getToken() {
    return sessionStorage.getItem(TOKEN_KEY);
}


export function setToken(token) {
    sessionStorage.setItem(TOKEN_KEY, token);
}


export function clearToken() {
    sessionStorage.removeItem(TOKEN_KEY);
}


export class ApiError extends Error {
    constructor(message, status) {
        super(message);

        this.name = "ApiError";
        this.status = status;
    }
}


export async function apiRequest(
    endpoint,
    options = {}
) {
    const url = new URL(endpoint, API_BASE_URL);

    if (url.origin !== API_BASE_URL) {
        throw new Error("Invalid API destination.");
    }

    const headers = new Headers(
        options.headers || {}
    );

    headers.set("Accept", "application/json");

    const token = getToken();

    if (token) {
        headers.set(
            "Authorization",
            `Bearer ${token}`
        );
    }

    let body = options.body;

    if (
        body != null &&
        typeof body === "object" &&
        !(body instanceof FormData) &&
        !(body instanceof Blob)
    ) {
        headers.set(
            "Content-Type",
            "application/json"
        );

        body = JSON.stringify(body);
    }

    const response = await fetch(url, {
        ...options,
        headers,
        body,
        cache: "no-store",
        redirect: "error"
    });

    if (response.status === 401) {
        clearToken();
    }

    if (!response.ok) {
        let message = `Request failed (${response.status})`;

        try {
            const error = await response.json();

            if (typeof error.detail === "string") {
                message = error.detail;
            }
        } catch {
            // Keep the default error message.
        }

        throw new ApiError(
            message,
            response.status
        );
    }

    if (response.status === 204) {
        return null;
    }

    const contentType =
        response.headers.get("content-type") || "";

    if (contentType.includes("application/json")) {
        return response.json();
    }

    return response.blob();
}


export const api = {
    get(endpoint) {
        return apiRequest(endpoint);
    },

    post(endpoint, body) {
        return apiRequest(endpoint, {
            method: "POST",
            body
        });
    },

    patch(endpoint, body) {
        return apiRequest(endpoint, {
            method: "PATCH",
            body
        });
    },

    delete(endpoint) {
        return apiRequest(endpoint, {
            method: "DELETE"
        });
    }
};
