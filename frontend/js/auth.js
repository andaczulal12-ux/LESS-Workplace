
// LESS - Authentication

import {
    apiRequest,
    getToken,
    setToken,
    removeToken
} from "./api.js";

export async function login(email, password) {
    const result = await apiRequest(
        "/auth/login",
        {
            method: "POST",
            authenticated: false,
            body: JSON.stringify({
                email,
                password
            })
        }
    );

    if (
        typeof result.access_token !== "string" ||
        !result.access_token
    ) {
        throw new Error("Invalid login response.");
    }

    setToken(result.access_token);

    return result;
}

export async function getCurrentUser() {
    return apiRequest("/auth/me");
}

export async function getPermissions() {
    return apiRequest("/auth/permissions");
}

export function logout() {
    removeToken();

    window.location.replace(
        "/app/pages/login.html"
    );
}

export async function requireAuth() {
    if (!getToken()) {
        logout();
        return null;
    }

    return getCurrentUser();
}

/* Login page */

const loginForm =
    document.getElementById("login-form");

if (loginForm) {
    const emailInput =
        document.getElementById("email");

    const passwordInput =
        document.getElementById("password");

    const loginButton =
        document.getElementById("login-button");

    const errorBox =
        document.getElementById("login-error");

    const togglePassword =
        document.getElementById("toggle-password");

    togglePassword.addEventListener(
        "click",
        () => {
            const isHidden =
                passwordInput.type === "password";

            passwordInput.type =
                isHidden ? "text" : "password";

            togglePassword.textContent =
                isHidden ? "Hide" : "Show";

            togglePassword.setAttribute(
                "aria-label",
                isHidden
                    ? "Hide password"
                    : "Show password"
            );

            togglePassword.setAttribute(
                "aria-pressed",
                String(isHidden)
            );
        }
    );

    loginForm.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();

            errorBox.hidden = true;
            errorBox.textContent = "";

            loginButton.disabled = true;
            loginButton.textContent =
                "Signing in...";

            try {
                await login(
                    emailInput.value.trim(),
                    passwordInput.value
                );

                window.location.replace(
                    "/app/"
                );

            } catch (error) {
                errorBox.textContent =
                    error.message;

                errorBox.hidden = false;

            } finally {
                loginButton.disabled = false;
                loginButton.textContent =
                    "Sign in →";
            }
        }
    );
}
