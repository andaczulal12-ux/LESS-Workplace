
import {
    api,
    getToken,
    setToken,
    clearToken
} from "./api.js";


export async function login(email, password) {
    clearToken();

    const response = await api.post(
        "/auth/login",
        {
            email: email.trim().toLowerCase(),
            password
        }
    );

    if (
        typeof response.access_token !== "string" ||
        !response.access_token
    ) {
        throw new Error("Invalid login response.");
    }

    setToken(response.access_token);

    try {
        return await getSession();

    } catch (error) {
        clearToken();
        throw error;
    }
}


export async function getCurrentUser() {
    return api.get("/auth/me");
}


export async function getPermissions() {
    const response = await api.get(
        "/auth/permissions"
    );

    return response.permissions;
}


export async function getSession() {
    if (!getToken()) {
        return null;
    }

    const [user, permissions] = await Promise.all([
        getCurrentUser(),
        getPermissions()
    ]);

    return {
        user,
        permissions
    };
}


export function isAuthenticated() {
    return Boolean(getToken());
}


export function logout() {
    clearToken();

    window.location.hash = "login";
    window.location.reload();
}


export async function sendHeartbeat() {
    return api.post("/presence/heartbeat");
}
