import {
    getConversations,
    getConversation,
    sendMessage,
    sendAttachment,
    markConversationRead,
    getUnreadMessages,
    downloadAttachment
} from "./messages-service.js";

import { getEmployees } from "./people-service.js";
import { getIcon, updateBadge } from "./navigation.js";
import { logout } from "./auth.js";


function getInitials(name) {
    return (name || "User")
        .trim()
        .split(/\s+/)
        .slice(0, 2)
        .map(part => part[0].toUpperCase())
        .join("");
}


function formatTime(value) {
    if (!value) return "";

    const normalized = value.includes("T")
        ? value
        : value.replace(" ", "T") + "Z";

    const date = new Date(normalized);

    if (Number.isNaN(date.getTime())) {
        return "";
    }

    return date.toLocaleTimeString("en-GB", {
        hour: "2-digit",
        minute: "2-digit"
    });
}


function formatFileSize(bytes) {
    if (bytes >= 1024 * 1024) {
        return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
    }

    return `${Math.ceil(bytes / 1024)} KB`;
}


/* Message Bubble */

function createMessageBubble(message, currentUser) {

    const ownMessage =
        message.sender_id === currentUser.id;

    const row = document.createElement("div");

    row.className = ownMessage
        ? "chat-message-row outgoing"
        : "chat-message-row incoming";

    const bubble = document.createElement("div");

    bubble.className = "chat-message-bubble";

    if (message.content) {

        const text = document.createElement("p");

        text.className = "chat-message-text";
        text.textContent = message.content;

        bubble.append(text);
    }


    /* Attachments */

    const attachments = message.attachments || [];

    attachments.forEach(attachment => {

        const button = document.createElement("button");

        button.type = "button";
        button.className = "chat-attachment";

        button.innerHTML = `
            <span class="chat-attachment-icon">
                ${getIcon("documents")}
            </span>

            <span class="chat-attachment-info">
                <strong></strong>
                <small></small>
            </span>

            <span class="chat-download-icon">
                ↓
            </span>
        `;

        button.querySelector("strong").textContent =
            attachment.original_filename;

        button.querySelector("small").textContent =
            formatFileSize(attachment.file_size);

        button.addEventListener("click", async () => {

            button.disabled = true;

            try {

                await downloadAttachment(
                    attachment.id,
                    attachment.original_filename
                );

            } catch (error) {

                if (error.status === 401) {
                    logout();
                    return;
                }

                alert("Unable to download attachment.");

            } finally {

                button.disabled = false;
            }
        });

        bubble.append(button);
    });


    /* Time & Read Status */

    const metadata = document.createElement("div");

    metadata.className = "chat-message-metadata";

    const time = document.createElement("span");

    time.textContent = formatTime(
        message.created_at
    );

    metadata.append(time);

    if (ownMessage) {

        const status = document.createElement("span");

        status.className = "chat-read-status";

        status.textContent = message.read_at
            ? "✓✓"
            : "✓";

        status.title = message.read_at
            ? "Read"
            : "Sent";

        metadata.append(status);
    }

    bubble.append(metadata);

    row.append(bubble);

    return row;
}


/* Main Messages Page */

export function renderMessages(
    content,
    currentUser
) {
    const page = document.createElement("section");

    page.className = "messages-page";

    page.innerHTML = `
        <div class="messages-heading">

            <div class="welcome-eyebrow">
                COMMUNICATION CENTER
            </div>

            <h1>Messages</h1>

            <p>Stay connected with your colleagues.</p>

        </div>

        <div class="glass-card messages-layout">

            <aside class="chat-sidebar">

                <div class="chat-sidebar-header">

                    <h2>Chats</h2>

                    <button
                        type="button"
                        class="new-chat-button"
                        title="New conversation"
                        aria-label="New conversation"
                    >
                        +
                    </button>

                </div>

                <div class="chat-search">

                    ${getIcon("search")}

                    <input
                        type="search"
                        placeholder="Search colleagues..."
                        aria-label="Search colleagues"
                    >

                </div>

                <div class="chat-list"></div>

            </aside>

            <section class="chat-main">

                <div class="chat-header"></div>

                <div
                    class="chat-history"
                    aria-label="Message history"
                ></div>

                <div
                    class="chat-error"
                    role="alert"
                    hidden
                ></div>

                <form class="chat-composer" hidden>

                    <div class="chat-file-preview" hidden>

                        <span></span>

                        <button
                            type="button"
                            class="remove-chat-file"
                            aria-label="Remove attachment"
                        >
                            ×
                        </button>

                    </div>

                    <div class="chat-composer-row">

                        <input
                            type="file"
                            class="chat-file-input"
                            accept=".pdf,.docx,.xlsx,.pptx,.txt,.csv,.png,.jpg,.jpeg"
                            hidden
                        >

                        <button
                            type="button"
                            class="chat-attach-button"
                            aria-label="Attach file"
                            title="Attach file"
                        >
                            ${getIcon("documents")}
                        </button>

                        <textarea
                            class="chat-message-input"
                            placeholder="Write a message..."
                            aria-label="Write a message"
                            maxlength="5000"
                            rows="1"
                        ></textarea>

                        <button
                            type="submit"
                            class="chat-send-button"
                        >
                            Send
                        </button>

                    </div>

                </form>

            </section>

        </div>
    `;

    const chatList = page.querySelector(".chat-list");
    const chatHeader = page.querySelector(".chat-header");
    const history = page.querySelector(".chat-history");
    const composer = page.querySelector(".chat-composer");
    const search = page.querySelector(".chat-search input");
    const messageInput = page.querySelector(".chat-message-input");
    const fileInput = page.querySelector(".chat-file-input");
    const filePreview = page.querySelector(".chat-file-preview");
    const sendButton = page.querySelector(".chat-send-button");
    const errorBox = page.querySelector(".chat-error");

    let employees = [];
    let conversations = [];
    let activeEmployee = null;
    let selectedFile = null;
    let showAllEmployees = true;
    let conversationVersion = 0;
    let sending = false;
    let refreshing = false;
    let pollingTimer = null;
    let lastSnapshot = "";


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

        showError(
            error.message || "Something went wrong."
        );
    }


    function clearFile() {

        selectedFile = null;
        fileInput.value = "";
        filePreview.hidden = true;
    }


    /* Conversation List */

    function renderChatList() {

        const query = search.value
            .trim()
            .toLowerCase();

        chatList.replaceChildren();

        const available = employees.filter(employee => {

            if (employee.id === currentUser.id) {
                return false;
            }

            return (
                employee.full_name
                    .toLowerCase()
                    .includes(query)
                ||
                employee.department
                    .toLowerCase()
                    .includes(query)
            );
        });

        const ordered = available.map(employee => {

            const conversation = conversations.find(item =>
                Number(
                    item.employee_id ??
                    item.other_user_id ??
                    item.user_id
                ) === employee.id
            );

            return {
                employee,
                conversation
            };
        });

        ordered.sort((a, b) => {

            const first = Number(
                a.conversation?.last_message_id || 0
            );

            const second = Number(
                b.conversation?.last_message_id || 0
            );

            return second - first;
        });

        const visible = ordered.filter(item =>
            showAllEmployees ||
            query ||
            item.conversation ||
            item.employee.id === activeEmployee?.id
        );

        if (!visible.length) {

            const empty = document.createElement("p");

            empty.className = "chat-list-empty";

            empty.textContent = query
                ? "No matching colleagues."
                : "Start a new conversation.";

            chatList.append(empty);

            return;
        }

        visible.forEach(({ employee, conversation }) => {

            const button = document.createElement("button");

            button.type = "button";

            button.className = "chat-list-item";

            button.classList.toggle(
                "active",
                employee.id === activeEmployee?.id
            );

            button.innerHTML = `
                <div class="chat-avatar"></div>

                <div class="chat-list-info">
                    <strong></strong>
                    <small></small>
                </div>

                <span class="chat-unread-badge" hidden></span>
            `;

            button.querySelector(
                ".chat-avatar"
            ).textContent = getInitials(
                employee.full_name
            );

            button.querySelector(
                "strong"
            ).textContent = employee.full_name;

            button.querySelector(
                "small"
            ).textContent =
                conversation?.last_message_content ||
                conversation?.last_message ||
                employee.position;

            const unread = Number(
                conversation?.unread_count || 0
            );

            const badge = button.querySelector(
                ".chat-unread-badge"
            );

            badge.hidden = unread <= 0;

            badge.textContent = unread > 99
                ? "99+"
                : String(unread);

            button.addEventListener("click", () => {
                selectEmployee(employee);
            });

            chatList.append(button);
        });
    }


    /* Chat Header */

    function renderChatHeader() {

        chatHeader.innerHTML = `
            <div class="chat-avatar"></div>

            <div class="chat-header-info">
                <h2></h2>
                <span></span>
            </div>
        `;

        chatHeader.querySelector(
            ".chat-avatar"
        ).textContent = getInitials(
            activeEmployee.full_name
        );

        chatHeader.querySelector(
            "h2"
        ).textContent = activeEmployee.full_name;

        const status = chatHeader.querySelector("span");

        const online =
            activeEmployee.status === "online";

        status.textContent = online
            ? "Online"
            : "Offline";

        status.className = online
            ? "chat-online"
            : "chat-offline";
    }


    /* Message History */

    async function loadMessages(forceScroll = false) {

        if (!activeEmployee) return;

        const employeeId = activeEmployee.id;
        const version = ++conversationVersion;

        try {

            const response = await getConversation(
                employeeId,
                50
            );

            if (
                !page.isConnected ||
                version !== conversationVersion ||
                activeEmployee?.id !== employeeId
            ) {
                return;
            }

            const messages = Array.isArray(response)
                ? response
                : response.messages || [];

            const snapshot = JSON.stringify(messages);

            const nearBottom =
                history.scrollHeight -
                history.scrollTop -
                history.clientHeight < 100;

            if (snapshot !== lastSnapshot || forceScroll) {

                history.replaceChildren();

                if (!messages.length) {

                    const empty = document.createElement("p");

                    empty.className = "chat-empty-state";

                    empty.textContent =
                        "Start your conversation with a message.";

                    history.append(empty);
                }

                messages.forEach(message => {

                    history.append(
                        createMessageBubble(
                            message,
                            currentUser
                        )
                    );
                });

                lastSnapshot = snapshot;

                if (forceScroll || nearBottom) {
                    history.scrollTop =
                        history.scrollHeight;
                }
            }

            const unread = messages.filter(message =>
                message.sender_id === employeeId &&
                !message.read_at
            );

            if (unread.length && !document.hidden) {

                const lastId = Math.max(
                    ...unread.map(message => message.id)
                );

                await markConversationRead(
                    employeeId,
                    lastId
                );
            }

        } catch (error) {

            if (version === conversationVersion) {
                handleError(error);
            }
        }
    }


    /* Select Conversation */

    async function selectEmployee(employee) {

        if (sending) return;

        activeEmployee = employee;

        conversationVersion++;
        lastSnapshot = "";

        clearFile();
        showError("");

        messageInput.value = "";

        renderChatHeader();
        renderChatList();

        composer.hidden = false;

        history.textContent = "Loading messages...";

        await loadMessages(true);

        messageInput.focus();
    }


    /* Refresh Conversation Data */

    async function refreshConversations() {

        const response = await getConversations();

        if (!page.isConnected) return;

        conversations = Array.isArray(response)
            ? response
            : response.conversations || [];

        renderChatList();

        const unread = await getUnreadMessages();

        if (page.isConnected) {
            updateBadge(
                "messages",
                unread.unread_count
            );
        }
    }


    /* File Selection */

    page.querySelector(
        ".chat-attach-button"
    ).addEventListener("click", () => {
        if (!sending) fileInput.click();
    });

    fileInput.addEventListener("change", () => {

        const file = fileInput.files[0];

        if (!file) return;

        if (
            file.size === 0 ||
            file.size > 10 * 1024 * 1024
        ) {
            clearFile();

            showError(
                "Choose a file smaller than 10 MB."
            );

            return;
        }

        selectedFile = file;

        filePreview.querySelector(
            "span"
        ).textContent =
            `${file.name} · ${formatFileSize(file.size)}`;

        filePreview.hidden = false;

        showError("");
    });

    page.querySelector(
        ".remove-chat-file"
    ).addEventListener("click", () => {
        if (!sending) clearFile();
    });


    /* Send Message */

    composer.addEventListener("submit", async event => {

        event.preventDefault();

        if (!activeEmployee || sending) return;

        const text = messageInput.value.trim();

        if (!text && !selectedFile) return;

        const employeeId = activeEmployee.id;

        sending = true;
        sendButton.disabled = true;
        messageInput.disabled = true;

        showError("");

        try {

            if (selectedFile) {

                await sendAttachment(
                    employeeId,
                    selectedFile,
                    text
                );

            } else {

                await sendMessage(
                    employeeId,
                    text
                );
            }

            messageInput.value = "";

            clearFile();

            await loadMessages(true);

            await refreshConversations();

        } catch (error) {

            handleError(error);

        } finally {

            sending = false;
            sendButton.disabled = false;
            messageInput.disabled = false;

            if (page.isConnected) {
                messageInput.focus();
            }
        }
    });


    /* Enter to Send */

    messageInput.addEventListener("keydown", event => {

        if (
            event.key === "Enter" &&
            !event.shiftKey &&
            !event.isComposing
        ) {
            event.preventDefault();

            composer.requestSubmit();
        }
    });


    /* Search & New Chat */

    search.addEventListener("input", renderChatList);

    page.querySelector(
        ".new-chat-button"
    ).addEventListener("click", () => {

        showAllEmployees = !showAllEmployees;

        renderChatList();

        search.focus();
    });


    /* Automatic Refresh */

    async function pollMessages() {

        if (!page.isConnected) {

            clearInterval(pollingTimer);

            return;
        }

        if (document.hidden || sending || refreshing) {
            return;
        }

        refreshing = true;

        try {

            await loadMessages();

            await refreshConversations();

        } catch (error) {

            handleError(error);

        } finally {

            refreshing = false;
        }
    }


    /* Initialize Page */

    async function initialize() {

        history.textContent =
            "Select a colleague to start chatting.";

        chatList.textContent =
            "Loading conversations...";

        try {

            const employeeResponse = await getEmployees();

            employees = Array.isArray(employeeResponse)
                ? employeeResponse
                : employeeResponse.employees || [];

            renderChatList();

            if (!page.isConnected) return;

            await refreshConversations();

            const selectedId = Number(
                sessionStorage.getItem(
                    "less_selected_employee"
                )
            );

            sessionStorage.removeItem(
                "less_selected_employee"
            );

            const selected = employees.find(employee =>
                employee.id === selectedId &&
                employee.id !== currentUser.id
            );

            if (selected) {

                await selectEmployee(selected);
            }

            if (page.isConnected) {

                pollingTimer = setInterval(
                    pollMessages,
                    5000
                );
            }

        } catch (error) {

            handleError(error);
        }
    }

    content.replaceChildren(page);

    initialize();
}

