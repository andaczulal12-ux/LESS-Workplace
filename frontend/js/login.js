
import { login } from "./auth.js";


export function renderLogin(container, onSuccess) {
    const screen = document.createElement("section");

    screen.className = "less-login-screen";

    screen.innerHTML = `
        <div class="less-login-card">

            <div class="less-login-brand">
                LESS.
            </div>

            <p class="less-login-slogan">
                Less work. More impact.
            </p>

            <div class="less-login-heading">
                <h1>Welcome back.</h1>

                <p>
                    Sign in to your digital workplace.
                </p>
            </div>

            <form class="less-login-form">

                <div class="less-login-field">

                    <label for="login-email">
                        Email address
                    </label>

                    <input
                        id="login-email"
                        name="email"
                        type="email"
                        placeholder="name@less.example"
                        autocomplete="username"
                        required
                    >

                </div>

                <div class="less-login-field">

                    <label for="login-password">
                        Password
                    </label>

                    <div class="less-password-wrapper">

                        <input
                            id="login-password"
                            name="password"
                            type="password"
                            placeholder="Enter your password"
                            autocomplete="current-password"
                            required
                        >

                        <button
                            type="button"
                            class="less-password-toggle"
                            aria-label="Show password"
                            aria-pressed="false"
                        >
                            Show
                        </button>

                    </div>

                </div>

                <p
                    class="less-login-error"
                    role="alert"
                    hidden
                ></p>

                <button
                    type="submit"
                    class="less-login-submit"
                >
                    Sign in
                </button>

            </form>

            <div class="less-login-footer">
                Your workplace. Simplified.
            </div>

        </div>
    `;

    const form = screen.querySelector(
        ".less-login-form"
    );

    const emailInput = screen.querySelector(
        "#login-email"
    );

    const passwordInput = screen.querySelector(
        "#login-password"
    );

    const passwordToggle = screen.querySelector(
        ".less-password-toggle"
    );

    const submitButton = screen.querySelector(
        ".less-login-submit"
    );

    const errorMessage = screen.querySelector(
        ".less-login-error"
    );


    passwordToggle.addEventListener("click", () => {
        const showPassword =
            passwordInput.type === "password";

        passwordInput.type = showPassword
            ? "text"
            : "password";

        passwordToggle.textContent = showPassword
            ? "Hide"
            : "Show";

        passwordToggle.setAttribute(
            "aria-label",
            showPassword
                ? "Hide password"
                : "Show password"
        );

        passwordToggle.setAttribute(
            "aria-pressed",
            String(showPassword)
        );
    });


    form.addEventListener("submit", async event => {
        event.preventDefault();

        if (submitButton.disabled) {
            return;
        }

        errorMessage.hidden = true;
        errorMessage.textContent = "";

        submitButton.disabled = true;
        submitButton.textContent = "Signing in...";

        try {
            const session = await login(
                emailInput.value,
                passwordInput.value
            );

            passwordInput.value = "";

            await onSuccess(session);

        } catch (error) {
            if (error.status === 401) {
                errorMessage.textContent =
                    "Incorrect email or password.";
            } else {
                errorMessage.textContent =
                    "Unable to sign in. Please try again.";
            }

            errorMessage.hidden = false;

        } finally {
            submitButton.disabled = false;
            submitButton.textContent = "Sign in";
        }
    });

    container.replaceChildren(screen);

    emailInput.focus();
}
