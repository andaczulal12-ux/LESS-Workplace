import { askAssistant } from "./assistant-service.js";
import { flyLessieTo } from "./lessie.js";
import { navigateTo } from "./navigation.js";

let panel = null;
let busy = false;

function addMessage(container, text, role) {
    const message = document.createElement("div");

    message.className = `quick-message ${role}`;
    message.textContent = text;

    container.append(message);
    container.scrollTop = container.scrollHeight;
}

function getTarget(response) {
    const targets = {
        find_document: "documents",
        find_employee: "people",
        get_working_hours: "time",
        get_earnings: "earnings"
    };

    if (response.intent !== "navigate") {
        return targets[response.intent] || null;
    }

    const allowed = [
        "dashboard", "people", "organization",
        "messages", "inbox", "time",
        "earnings", "documents", "profile"
    ];

    const candidates = [
        response.result?.target_id,
        response.result?.target,
        response.result?.page,
        response.result?.path
    ];

    for (const candidate of candidates) {
        if (typeof candidate !== "string") continue;

        const name = candidate
            .replace(/^nav-/, "")
            .replace(/^[/#]+/, "");

        if (allowed.includes(name)) {
            return name;
        }
    }

    return null;
}

export function closeQuickAssistant() {
    if (panel) {
        panel.remove();
        panel = null;
    }

    document.getElementById("lessie-launcher")
        ?.setAttribute("aria-expanded", "false");
}

export function toggleQuickAssistant() {
    if (panel) {
        closeQuickAssistant();
        return;
    }

    panel = document.createElement("section");

    panel.className = "quick-assistant-panel";

    panel.setAttribute("role", "region");
    panel.setAttribute("aria-label", "Ask Lessie");

    panel.innerHTML = `
        <header class="quick-assistant-header">
            <div>
                <h2>Ask Lessie</h2>
                <p>Your AI workplace companion</p>
            </div>

            <button type="button"
                    class="quick-close"
                    aria-label="Close assistant">
                &times;
            </button>
        </header>

        <div class="quick-assistant-chat"
             role="log"
             aria-live="polite">
        </div>

        <form class="quick-assistant-form">
            <input
                type="text"
                placeholder="Ask me anything..."
                aria-label="Your question"
                maxlength="2000"
                required
            >
            <button type="submit"
                    aria-label="Send message">
                &#10148;
            </button>
        </form>

        <button type="button"
                class="quick-open-full">
            Open full assistant
        </button>
    `;

    const currentPanel = panel;

    const chat = panel.querySelector(
        ".quick-assistant-chat"
    );

    const form = panel.querySelector(
        ".quick-assistant-form"
    );

    const input = form.querySelector("input");

    const submit = form.querySelector("button");

    addMessage(
        chat,
        "Hello! How can I help you today?",
        "assistant"
    );

    panel.querySelector(".quick-close")
        .addEventListener("click", closeQuickAssistant);

    panel.querySelector(".quick-open-full")
        .addEventListener("click", () => {
            closeQuickAssistant();
            navigateTo("assistant");
        });

    panel.addEventListener("keydown", event => {
        if (event.key === "Escape") {
            closeQuickAssistant();

            document.getElementById(
                "lessie-launcher"
            )?.focus();
        }
    });

    form.addEventListener("submit", async event => {
        event.preventDefault();

        const text = input.value.trim();

        if (!text || busy) return;

        busy = true;
        submit.disabled = true;

        addMessage(chat, text, "user");

        input.value = "";

        addMessage(
            chat,
            "Thinking...",
            "assistant"
        );

        const loading = chat.lastElementChild;

        try {
            const response = await askAssistant(text);

            if (!currentPanel.isConnected) return;

            loading.remove();

            addMessage(
                chat,
                response.message || "How else can I help?",
                "assistant"
            );

            const target = getTarget(response);

            if (
                target &&
                document.getElementById(`nav-${target}`)
            ) {
                const button =
                    document.createElement("button");

                button.type = "button";
                button.className = "quick-navigation-button";
                button.textContent = "Take me there";

                button.addEventListener("click", () => {
                    closeQuickAssistant();
                    navigateTo(target);
                });

                chat.append(button);

                void flyLessieTo(`nav-${target}`)
                    .catch(console.warn);
            }

            chat.scrollTop = chat.scrollHeight;

        } catch (error) {
            if (!currentPanel.isConnected) return;

            loading.remove();

            addMessage(
                chat,
                error.status === 503
                    ? "AI is currently unavailable."
                    : "Unable to complete your request.",
                "assistant"
            );

        } finally {
            busy = false;
            submit.disabled = false;
        }
    });

    document.body.append(panel);

    document.getElementById("lessie-launcher")
        ?.setAttribute("aria-expanded", "true");

    input.focus();
}
