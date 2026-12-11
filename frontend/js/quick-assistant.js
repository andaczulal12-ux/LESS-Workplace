import { isGuideTarget, guideToTarget } from "./navigation-engine.js";
import { askWithTimeout } from "./assistant-utils.js";
import { flyLessieTo } from "./lessie.js";
import { navigateTo } from "./navigation.js";

let panel = null;
let positionObserver = null;

function positionQuickAssistant() {
    if (!panel) return;

    const launcher = document.getElementById("lessie-launcher");
    const sidebar = document.getElementById("sidebar");

    if (!launcher) return;

    const collapsed = document.querySelector(".workspace-layout")
        ?.classList.contains("sidebar-collapsed");

    const anchor = launcher.getBoundingClientRect();
    const scale = Number(getComputedStyle(document.documentElement).zoom) || 1;

    const viewportWidth = window.innerWidth;
    const viewportHeight = window.innerHeight;
    const gap = 14;

    panel.style.setProperty("position", "fixed", "important");
    panel.style.setProperty("bottom", "auto", "important");
    panel.style.setProperty("right", "auto", "important");
    panel.style.setProperty("box-sizing", "border-box");

    panel.style.width = `${Math.min(350, (viewportWidth - 28) / scale)}px`;

    const belowLauncher = collapsed || !sidebar;
    const availableHeight = belowLauncher
        ? viewportHeight - anchor.bottom - gap * 2
        : viewportHeight - gap * 2;

    panel.style.maxHeight = `${Math.max(120, availableHeight / scale)}px`;

    const bounds = panel.getBoundingClientRect();

    let left;
    let top;

    if (belowLauncher) {
        left = anchor.left;
        top = anchor.bottom + gap;
    } else {
        const sidebarBounds = sidebar.getBoundingClientRect();
        left = sidebarBounds.right + gap;
        top = anchor.bottom - bounds.height;
    }

    left = Math.max(gap, Math.min(
        left, viewportWidth - bounds.width - gap
    ));

    top = Math.max(gap, Math.min(
        top, viewportHeight - bounds.height - gap
    ));

    panel.style.setProperty("left", `${left / scale}px`, "important");
    panel.style.setProperty("top", `${top / scale}px`, "important");
}

const UI_TARGETS = new Set([
    "header-search",
    "header-notifications",
    "header-profile"
]);

const ALLOWED_PAGES = new Set([
    "dashboard",
    "people",
    "organization",
    "messages",
    "inbox",
    "time",
    "earnings",
    "documents",
    "profile"
]);

function addMessage(container, text, role) {
    const message = document.createElement("div");

    message.className = `quick-message ${role}`;
    message.textContent = text;

    container.append(message);
    container.scrollTop = container.scrollHeight;

    return message;
}


async function handleAdvancedGuidance(response) {
    if (response.intent !== "navigate") {
        return null;
    }

    const id = response.result?.target_id;

    if (!isGuideTarget(id)) {
        return null;
    }

    return await guideToTarget(id);
}

function getTarget(response) {
    const targets = {
        find_document: "documents",
        find_employee: "people",
        get_working_hours: "time",
        get_earnings: "earnings"
    };

    if (response.intent !== "navigate") {
        const page = targets[response.intent];

        return page
            ? { page, id: `nav-${page}`, element: false }
            : null;
    }

    const id = response.result?.target_id;

    if (UI_TARGETS.has(id)) {
        return {
            id,
            page: null,
            element: true
        };
    }

    const candidates = [
        id,
        response.result?.target,
        response.result?.page,
        response.result?.path
    ];

    for (const candidate of candidates) {
        if (typeof candidate !== "string") continue;

        const page = candidate
            .replace(/^nav-/, "")
            .replace(/^[/#]+/, "");

        if (ALLOWED_PAGES.has(page)) {
            return {
                page,
                id: `nav-${page}`,
                element: false
            };
        }
    }

    return null;
}



export function closeQuickAssistant() {
    window.removeEventListener("resize", positionQuickAssistant);
    window.removeEventListener("scroll", positionQuickAssistant, true);

    positionObserver?.disconnect();
    positionObserver = null;
    panel?.remove();
    panel = null;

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

    let busy = false;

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

        const loading = addMessage(
            chat,
            "Thinking...",
            "assistant"
        );

        try {
            const response = await askWithTimeout(text);

            if (!currentPanel.isConnected) return;

            loading.remove();

            addMessage(
                chat,
                response.message || "How else can I help?",
                "assistant"
            );


            const guideId = response.result?.target_id;

            if (
                response.intent === "navigate" &&
                isGuideTarget(guideId)
            ) {
                const guidance = await handleAdvancedGuidance(response);

                if (!currentPanel.isConnected) return;

                if (!guidance?.success) {
                    addMessage(
                        chat,
                        guidance?.message || "Unable to locate this feature.",
                        "assistant"
                    );
                }

                const repeat = document.createElement("button");

                repeat.type = "button";
                repeat.className = "quick-navigation-button";
                repeat.textContent = "Show me again";

                repeat.addEventListener("click", async () => {
                    repeat.disabled = true;

                    try {
                        const result = await guideToTarget(guideId);

                        if (!result.success) {
                            addMessage(chat, result.message, "assistant");
                        }
                    } catch {
                        addMessage(chat, "Guidance unavailable.", "assistant");
                    } finally {
                        repeat.disabled = false;
                    }
                });

                chat.append(repeat);
                chat.scrollTop = chat.scrollHeight;

                return;
            }

            const target = getTarget(response);


            if (!target) return;

            const element = document.getElementById(
                target.id
            );

            if (
                !element ||
                !element.getClientRects().length ||
                element.closest("[hidden]")
            ) {
                addMessage(
                    chat,
                    "This feature is currently unavailable.",
                    "assistant"
                );

                return;
            }

            const button = document.createElement("button");

            button.type = "button";
            button.className = "quick-navigation-button";

            button.textContent = target.element
                ? "Show me again"
                : "Take me there";

            button.addEventListener("click", async () => {
                if (target.element) {
                    await flyLessieTo(target.id)
                        .catch(console.warn);

                    return;
                }

                try {
                    const success = navigateTo(target.page);

                    if (success === false) {
                        throw new Error("Navigation denied");
                    }

                    closeQuickAssistant();

                } catch (error) {
                    addMessage(
                        chat,
                        "Unable to open this page.",
                        "assistant"
                    );
                }
            });

            chat.append(button);

            void flyLessieTo(target.id)
                .catch(console.warn);

            chat.scrollTop = chat.scrollHeight;

        } catch (error) {
            if (!currentPanel.isConnected) return;

            loading.remove();

            let message = "Unable to complete your request.";

            if (error.message === "AI_TIMEOUT") {
                message = "The AI took too long to respond. Please try again.";
            } else if (error.status === 503) {
                message = "AI is currently unavailable.";
            } else if (error.status === 429) {
                message = "Too many requests. Please try again later.";
            } else if (error.status === 401) {
                message = "Your session has expired. Please sign in again.";
            }

            addMessage(chat, message, "assistant");

        } finally {
            busy = false;
            submit.disabled = false;
        }
    });

    document.body.append(panel);

    positionQuickAssistant();

    window.addEventListener("resize", positionQuickAssistant);
    window.addEventListener("scroll", positionQuickAssistant, true);

    positionObserver = new MutationObserver(positionQuickAssistant);

    const layout = document.querySelector(".workspace-layout");

    if (layout) {
        positionObserver.observe(layout, {
            attributes: true,
            attributeFilter: ["class"]
        });
    }

    document.getElementById("lessie-launcher")
        ?.setAttribute("aria-expanded", "true");

    input.focus();
}

