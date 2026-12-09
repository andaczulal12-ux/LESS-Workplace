
import {
    getIcon,
    navigateTo
} from "./navigation.js";

import { api } from "./api.js";


function formatFileSize(bytes) {
    const size = Number(bytes) || 0;

    if (size >= 1048576) {
        return `${(size / 1048576).toFixed(1)} MB`;
    }

    return `${Math.max(1, Math.round(size / 1024))} KB`;
}


async function downloadDocument(item) {
    if (
        !Number.isSafeInteger(item.id) ||
        item.id <= 0
    ) {
        throw new Error("Invalid document ID.");
    }

    const blob = await api.get(
        `/documents/${item.id}/download`
    );

    if (!(blob instanceof Blob)) {
        throw new Error("Invalid document response.");
    }

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download =
        item.original_filename || "document.pdf";

    document.body.append(link);

    link.click();

    link.remove();

    setTimeout(() => {
        URL.revokeObjectURL(url);
    }, 1000);
}


function createDocumentRow(item) {
    const row = document.createElement("div");

    row.className = "recent-document-row";

    row.innerHTML = `
        <div class="recent-document-icon">
            ${getIcon("documents")}
        </div>

        <div class="recent-document-info">

            <strong class="recent-document-title"></strong>

            <span class="recent-document-meta"></span>

        </div>

        <button
            type="button"
            class="recent-document-download"
            aria-label="Download document"
        >

            <svg viewBox="0 0 24 24"
                 width="20"
                 height="20"
                 fill="none"
                 stroke="currentColor"
                 stroke-width="1.7"
                 stroke-linecap="round"
                 stroke-linejoin="round">

                <path d="M12 3v12m-5-5 5 5 5-5"/>

                <path d="M5 16v4h14v-4"/>

            </svg>

        </button>
    `;

    row.querySelector(
        ".recent-document-title"
    ).textContent = item.title;

    const scope = item.scope === "personal"
        ? "Personal"
        : "Company";

    const meta = row.querySelector(
        ".recent-document-meta"
    );

    meta.textContent =
        `${scope} · PDF · ${formatFileSize(item.file_size)}`;

    const button = row.querySelector(
        ".recent-document-download"
    );

    button.title = `Download ${item.title}`;

    button.setAttribute(
        "aria-label",
        button.title
    );

    button.addEventListener("click", async () => {
        button.disabled = true;

        try {
            await downloadDocument(item);

        } catch (error) {
            meta.textContent =
                "Download failed. Please try again.";

            console.error(
                "Document download failed:",
                error
            );

        } finally {
            button.disabled = false;
        }
    });

    return row;
}


export function renderRecentDocuments(
    container,
    documents
) {
    const panel = document.createElement("article");

    panel.className =
        "glass-card recent-documents-card";

    panel.innerHTML = `
        <div class="recent-documents-header">

            <h2>Recent documents</h2>

            <button
                type="button"
                class="recent-documents-view-all"
            >
                View all
            </button>

        </div>

        <div class="recent-documents-list"></div>
    `;

    panel.querySelector(
        ".recent-documents-view-all"
    ).addEventListener(
        "click",
        () => navigateTo("documents")
    );

    const list = panel.querySelector(
        ".recent-documents-list"
    );

    if (!documents.length) {
        const empty = document.createElement("p");

        empty.className = "recent-documents-empty";

        empty.textContent =
            "No documents available.";

        list.append(empty);

    } else {
        documents.slice(0, 3).forEach(item => {
            list.append(
                createDocumentRow(item)
            );
        });
    }

    container.append(panel);
}
