import { askWithTimeout, getAssistantErrorMessage } from "./assistant-utils.js";
import { isGuideTarget, guideToTarget } from "./navigation-engine.js";
import { flyLessieTo } from "./lessie.js";
import {
    askAssistant,
    getAssistantStatus,
    getSafeNavigationTarget,
    downloadAssistantDocument,
    SUGGESTED_PROMPTS
} from "./assistant-service.js";

import {
    getIcon,
    navigateTo
} from "./navigation.js";

import { logout } from "./auth.js";


export function renderAssistant(
    content,
    currentUser,
    permissions = []
) {

    const page = document.createElement("section");

    page.className = "assistant-page";

    page.innerHTML = `
        <div class="assistant-page-heading">

            <div class="welcome-eyebrow">
                YOUR INTELLIGENT WORKPLACE COMPANION
            </div>

            <h1>Meet Lessie.</h1>

            <p>Less searching. More doing.</p>

        </div>

        <div class="glass-card assistant-chat-card">

            <div class="assistant-chat-header">

                <div class="assistant-avatar">
                    ${getIcon("sparkle")}
                </div>

                <div class="assistant-identity">

                    <h2>Lessie</h2>

                    <span class="assistant-status">
                        Checking availability...
                    </span>

                </div>

                <button
                    type="button"
                    class="assistant-clear-button"
                >
                    Clear chat
                </button>

            </div>

            <div
                class="assistant-messages"
                role="log"
                aria-live="polite"
            ></div>

            <div class="assistant-suggestions">

                <p>Try asking me...</p>

                <div class="assistant-suggestions-grid"></div>

            </div>

            <div
                class="assistant-error"
                role="alert"
                hidden
            ></div>

            <form class="assistant-input-form">

                <textarea
                    rows="2"
                    maxlength="2000"
                    placeholder="Ask Lessie anything..."
                    aria-label="Message to Lessie"
                    required
                ></textarea>

                <button
                    type="submit"
                    class="assistant-send-button"
                    aria-label="Send message"
                >

                    <svg
                        width="22"
                        height="22"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2"
                        stroke-linecap="round"
                        stroke-linejoin="round"
                    >
                        <path d="M12 19V5"></path>
                        <path d="m5 12 7-7 7 7"></path>
                    </svg>

                </button>

            </form>

            <div class="assistant-footer">

                AI-powered assistance -
                Role-based access -
                Powered by Gemini

            </div>

        </div>
    `;


    const messages = page.querySelector(
        ".assistant-messages"
    );

    const suggestions = page.querySelector(
        ".assistant-suggestions"
    );

    const suggestionsGrid = page.querySelector(
        ".assistant-suggestions-grid"
    );

    const status = page.querySelector(
        ".assistant-status"
    );

    const form = page.querySelector(
        ".assistant-input-form"
    );

    const input = form.querySelector("textarea");

    const sendButton = page.querySelector(
        ".assistant-send-button"
    );

    const clearButton = page.querySelector(
        ".assistant-clear-button"
    );

    const errorBox = page.querySelector(
        ".assistant-error"
    );


    let busy = false;

    let available = null;


    function scrollToBottom() {

        messages.scrollTop =
            messages.scrollHeight;
    }


    function showError(message) {

        errorBox.textContent = message;

        errorBox.hidden = !message;
    }


    function handleError(error) {

        if (!page.isConnected) return;

        if (error.status === 401) {

            logout();

            return;
        }

        showError(getAssistantErrorMessage(error));
    }


    /* Chat Messages */

    function addMessage(text, sender) {

        const message = document.createElement("div");

        message.className =
            `assistant-message ${sender}`;

        const bubble = document.createElement("div");

        bubble.className = "assistant-message-bubble";

        const label = document.createElement("span");

        label.className = "assistant-message-label";

        label.textContent =
            sender === "user" ? "You" : "Lessie";

        const paragraph = document.createElement("p");

        paragraph.textContent = text;

        bubble.append(label, paragraph);

        message.append(bubble);

        messages.append(message);

        scrollToBottom();

        return bubble;
    }


    /* Result Cards */

    function createResultCard(title, subtitle) {

        const card = document.createElement("div");

        card.className = "assistant-result-card";

        const heading = document.createElement("strong");

        heading.textContent = title;

        card.append(heading);

        if (subtitle) {

            const description =
                document.createElement("span");

            description.textContent = subtitle;

            card.append(description);
        }

        return card;
    }


    function createActionButton(label, action) {

        const button = document.createElement("button");

        button.type = "button";

        button.className = "assistant-action-button";

        button.textContent = label;

        button.addEventListener("click", action);

        return button;
    }


    /* Document Results */

    function renderDocumentResults(container, result) {

        const documents = Array.isArray(result)
            ? result
            : result?.documents || [];

        if (!Array.isArray(documents)) return;

        documents.forEach(documentData => {

            const card = createResultCard(

                documentData.title || "Document",

                documentData.category || "PDF document"

            );

            const button = createActionButton(
                "Download PDF",
                async () => {

                    button.disabled = true;

                    showError("");

                    try {

                        await downloadAssistantDocument(

                            documentData.id ??
                                documentData.document_id,

                            documentData.original_filename ||
                                `${documentData.title || "document"}.pdf`

                        );

                    } catch (error) {

                        handleError(error);

                    } finally {

                        button.disabled = false;
                    }
                }
            );

            card.append(button);

            container.append(card);
        });
    }


    /* Employee Results */

    function renderEmployeeResults(container, result) {

        const employees = Array.isArray(result)
            ? result
            : result?.employees || [];

        if (!Array.isArray(employees)) return;

        employees.forEach(employee => {

            const card = createResultCard(

                employee.full_name || "Employee",

                [
                    employee.position,
                    employee.department
                ].filter(Boolean).join(" - ")

            );

            if (employee.email) {

                const email =
                    document.createElement("span");

                email.textContent = employee.email;

                card.append(email);
            }

            card.append(

                createActionButton(
                    "Open People",
                    () => navigateTo("people")
                )

            );

            container.append(card);
        });
    }


    /* Navigation Results */

    function renderNavigationResult(container, result) {

        if (isGuideTarget(result?.target_id)) {

            const card = createResultCard(
                result.page_name || "Workplace guidance",
                "Let Lessie show you the requested feature."
            );

            const button = createActionButton(
                "Show me again",
                async () => {

                    button.disabled = true;

                    try {

                        const guidance = await guideToTarget(
                            result.target_id
                        );

                        if (!guidance.success) {
                            showError(guidance.message);
                        }

                    } catch (error) {

                        showError(getAssistantErrorMessage(error));

                    } finally {

                        button.disabled = false;
                    }
                }
            );

            card.append(button);
            container.append(card);

            return;
        }


        const candidates = [

            result?.target,

            result?.target_id,

            result?.page,

            result?.path

        ];

        const target = candidates
            .map(getSafeNavigationTarget)
            .find(Boolean);

        if (!target) return;

        const card = createResultCard(

            result.page_name || target,

            "Open the requested workplace section."

        );

        card.append(

            createActionButton(
                "Take me there",
                () => {

                    const navigated = navigateTo(target);

                    if (navigated === false) {

                        showError(
                            "You do not have access to this page."
                        );
                    }
                }
            )

        );

        container.append(card);
    }


    /* Assistant Response */

    function renderAssistantResponse(response) {

        const bubble = addMessage(
            response.message,
            "assistant"
        );

        const result = response.result;

        if (!result) return;

        switch (response.intent) {

            case "find_document":

                renderDocumentResults(bubble, result);

                break;

            case "find_employee":

                renderEmployeeResults(bubble, result);

                break;

            case "navigate":

                renderNavigationResult(bubble, result);

                break;
        }

        scrollToBottom();
    }


    /* Loading State */

    function setBusy(value) {

        busy = value;

        input.disabled = value;

        sendButton.disabled =
            value || available === false;

        clearButton.disabled = value;

        suggestionsGrid.querySelectorAll(
            "button"
        ).forEach(button => {

            button.disabled =
                value || available === false;
        });
    }


    /* Send Message */

    async function sendMessage(message) {

        const text = String(message || "").trim();

        if (!text || busy) return;

        if (available === false) {

            showError(
                "The AI service is currently unavailable."
            );

            return;
        }

        if (text.length > 2000) {

            showError(
                "Messages cannot exceed 2000 characters."
            );

            return;
        }

        showError("");

        suggestions.hidden = true;

        input.value = "";

        addMessage(text, "user");

        setBusy(true);

        const loadingMessage = addMessage(
            "Thinking...",
            "assistant"
        );

        loadingMessage.classList.add(
            "assistant-thinking"
        );

        try {

            const response = await askWithTimeout(text);

            if (!page.isConnected) return;

            loadingMessage.parentElement.remove();

            renderAssistantResponse(response);
            void guideWithLessie(response, showError);

        } catch (error) {

            loadingMessage.parentElement?.remove();

            handleError(error);

        } finally {

            setBusy(false);

            if (page.isConnected) {

                input.focus();
            }
        }
    }


    /* Suggested Prompts */

    function renderSuggestions() {

        suggestionsGrid.replaceChildren();

        SUGGESTED_PROMPTS.forEach(prompt => {

            const button = document.createElement("button");

            button.type = "button";

            button.className = "assistant-suggestion-button";

            button.innerHTML = getIcon(prompt.icon);

            const title = document.createElement("span");

            title.textContent = prompt.title;

            button.append(title);

            button.disabled =
                busy || available === false;

            button.addEventListener(
                "click",
                () => sendMessage(prompt.message)
            );

            suggestionsGrid.append(button);
        });
    }


    /* Welcome Message */

    function resetChat() {

        messages.replaceChildren();

        showError("");

        suggestions.hidden = false;

        const firstName = String(
            currentUser?.full_name || "there"
        ).split(" ")[0];

        addMessage(

            `Hello, ${firstName}! I'm Lessie, your personal workplace assistant. How can I help you today?`,

            "assistant"

        );

        renderSuggestions();
    }


    /* Events */

    form.addEventListener("submit", event => {

        event.preventDefault();

        sendMessage(input.value);
    });


    input.addEventListener("keydown", event => {

        if (
            event.key === "Enter" &&
            !event.shiftKey &&
            !event.isComposing
        ) {

            event.preventDefault();

            sendMessage(input.value);
        }
    });


    clearButton.addEventListener("click", () => {

        if (!busy) {

            resetChat();
        }
    });


    /* AI Availability */

    async function checkAvailability() {

        try {

            const response = await getAssistantStatus();

            if (!page.isConnected) return;

            available = response.configured;

            status.textContent = available
                ? "AI assistant configured"
                : "AI service not configured";

            status.dataset.available =
                String(available);

            if (!available) {

                showError(
                    "The Gemini API key is not configured."
                );
            }

        } catch (error) {

            if (!page.isConnected) return;

            available = null;

            status.textContent =
                "Availability unknown";

            handleError(error);

        } finally {

            setBusy(busy);
        }
    }


    /* Initialize */

    content.replaceChildren(page);

    resetChat();

    checkAvailability();
}


async function guideWithLessie(response, reportError) {

    const guideId = response.result?.target_id;

    if (
        response.intent === "navigate" &&
        isGuideTarget(guideId)
    ) {
        try {
            const guidance = await guideToTarget(guideId);
            if (!guidance.success) reportError?.(guidance.message);
        } catch (error) {
            reportError?.(getAssistantErrorMessage(error));
        }

        return;
    }


    const targets = {
        find_document: "nav-documents",
        find_employee: "nav-people",
        get_working_hours: "nav-time",
        get_earnings: "nav-earnings"
    };

    let targetId = targets[response.intent];

    if (response.intent === "navigate") {

        const result = response.result;

        const candidates = [
            result?.target_id,
            result?.target,
            result?.page,
            result?.path
        ];

        const allowed = [
            "dashboard",
            "people",
            "organization",
            "messages",
            "inbox",
            "time",
            "earnings",
            "documents",
            "profile"
        ];

        for (const candidate of candidates) {

            if (typeof candidate !== "string") continue;

            const name = candidate
                .replace(/^nav-/, "")
                .replace(/^[/#]+/, "");

            if (allowed.includes(name)) {
                targetId = `nav-${name}`;
                break;
            }
        }
    }

    if (!targetId) return;

    try {
        await flyLessieTo(targetId);
    } catch (error) {
        console.warn("Lessie flight failed:", error);
    }
}
