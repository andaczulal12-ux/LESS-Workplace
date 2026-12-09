import {
    getDocuments,
    getDocumentCategories,
    downloadDocument,
    formatFileSize,
    formatDocumentDate
} from "./documents-service.js";

import { getIcon } from "./navigation.js";
import { logout } from "./auth.js";


export function renderDocuments(content, currentUser) {

    const page = document.createElement("section");

    page.className = "documents-page";

    page.innerHTML = `
        <div class="documents-page-heading">

            <div class="welcome-eyebrow">
                DOCUMENT MANAGEMENT
            </div>

            <h1>Document Center</h1>

            <p>
                Access and manage your workplace documents.
            </p>

        </div>

        <div class="documents-overview-grid">

            <div class="glass-card documents-overview-card">

                <div class="documents-overview-icon">
                    ${getIcon("documents")}
                </div>

                <span>All documents</span>

                <strong data-count="all">--</strong>

            </div>

            <div class="glass-card documents-overview-card">

                <div class="documents-overview-icon">
                    ${getIcon("documents")}
                </div>

                <span>Personal documents</span>

                <strong data-count="personal">--</strong>

            </div>

            <div class="glass-card documents-overview-card">

                <div class="documents-overview-icon">
                    ${getIcon("organization")}
                </div>

                <span>Company documents</span>

                <strong data-count="company">--</strong>

            </div>

        </div>

        <div class="glass-card documents-main-card">

            <div class="documents-toolbar">

                <div class="documents-tabs">

                    <button
                        type="button"
                        class="documents-tab active"
                        data-scope="all"
                        aria-pressed="true"
                    >
                        All documents
                    </button>

                    <button
                        type="button"
                        class="documents-tab"
                        data-scope="personal"
                        aria-pressed="false"
                    >
                        Personal
                    </button>

                    <button
                        type="button"
                        class="documents-tab"
                        data-scope="company"
                        aria-pressed="false"
                    >
                        Company
                    </button>

                </div>

                <div class="documents-filters">

                    <div class="documents-search">

                        ${getIcon("search")}

                        <input
                            type="search"
                            placeholder="Search documents..."
                            aria-label="Search documents"
                        >

                    </div>

                    <select
                        class="documents-category-filter"
                        aria-label="Filter by category"
                    >
                        <option value="">
                            All categories
                        </option>
                    </select>

                    <button
                        type="button"
                        class="documents-refresh-button"
                    >
                        Refresh
                    </button>

                </div>

            </div>

            <div class="documents-results-heading">

                <h2>Your documents</h2>

                <span class="documents-result-count"></span>

            </div>

            <div
                class="documents-error"
                role="alert"
                hidden
            ></div>

            <div class="documents-list"></div>

            <button
                type="button"
                class="documents-load-more"
                hidden
            >
                Load more documents
            </button>

        </div>

        <div class="documents-security-notice">

            ${getIcon("documents")}

            <p>
                Personal documents are private and accessible
                only to their authorized owner.
            </p>

        </div>
    `;


    const documentList = page.querySelector(
        ".documents-list"
    );

    const searchInput = page.querySelector(
        ".documents-search input"
    );

    const categoryFilter = page.querySelector(
        ".documents-category-filter"
    );

    const resultCount = page.querySelector(
        ".documents-result-count"
    );

    const errorBox = page.querySelector(
        ".documents-error"
    );

    const loadMore = page.querySelector(
        ".documents-load-more"
    );

    const refreshButton = page.querySelector(
        ".documents-refresh-button"
    );

    const tabs = Array.from(
        page.querySelectorAll(".documents-tab")
    );


    let selectedScope = "all";

    let categories = [];

    let offset = 0;

    let requestVersion = 0;

    let searchTimer = null;

    let loading = false;

    const pageSize = 20;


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
            error.message || "Unable to complete request."
        );
    }


    /* Document Statistics */

    async function loadStatistics() {

        try {

            const [all, personal, company] =
                await Promise.all([

                    getDocuments({
                        limit: 1
                    }),

                    getDocuments({
                        scope: "personal",
                        limit: 1
                    }),

                    getDocuments({
                        scope: "company",
                        limit: 1
                    })

                ]);

            if (!page.isConnected) return;

            const counts = {

                all: all.total_count,

                personal: personal.total_count,

                company: company.total_count

            };

            Object.entries(counts).forEach(
                ([name, count]) => {

                    page.querySelector(
                        `[data-count="${name}"]`
                    ).textContent =
                        Number.isSafeInteger(count)
                            ? count
                            : "--";
                }
            );

        } catch (error) {

            handleError(error);
        }
    }


    /* Categories */

    function renderCategories() {

        categoryFilter.replaceChildren(
            new Option("All categories", "")
        );

        categories
            .filter(category =>
                selectedScope === "all" ||
                category.scope === selectedScope
            )
            .forEach(category => {

                categoryFilter.append(
                    new Option(
                        category.name,
                        String(category.id)
                    )
                );
            });
    }


    async function loadCategories() {

        try {

            const response =
                await getDocumentCategories();

            if (!page.isConnected) return;

            categories = Array.isArray(response)
                ? response
                : response.categories;

            if (!Array.isArray(categories)) {

                categories = [];

                throw new Error(
                    "Unexpected category response."
                );
            }

            renderCategories();

        } catch (error) {

            handleError(error);
        }
    }


    /* Document Cards */

    function createDocumentCard(documentData) {

        const card = document.createElement("article");

        card.className = "documents-file-card";

        card.innerHTML = `
            <div class="documents-file-icon">

                ${getIcon("documents")}

                <span>PDF</span>

            </div>

            <div class="documents-file-information">

                <h3></h3>

                <p class="documents-file-description"></p>

                <div class="documents-file-metadata">

                    <span class="documents-file-category"></span>

                    <span class="documents-file-size"></span>

                    <span class="documents-file-date"></span>

                </div>

                <span class="documents-scope-badge"></span>

            </div>

            <button
                type="button"
                class="documents-download-button"
            >
                <svg
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="1.7"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    aria-hidden="true"
                >
                    <path d="M12 3v12"></path>
                    <path d="m7 10 5 5 5-5"></path>
                    <path d="M4 16v4h16v-4"></path>
                </svg>

                <span>Download</span>

            </button>
        `;


        card.querySelector("h3").textContent =
            documentData.title;

        const description = card.querySelector(
            ".documents-file-description"
        );

        description.textContent =
            documentData.description || "";

        description.hidden =
            !documentData.description;

        card.querySelector(
            ".documents-file-category"
        ).textContent =
            documentData.category || "Uncategorized";

        card.querySelector(
            ".documents-file-size"
        ).textContent =
            formatFileSize(documentData.file_size);

        card.querySelector(
            ".documents-file-date"
        ).textContent =
            formatDocumentDate(documentData.created_at);


        const scopeBadge = card.querySelector(
            ".documents-scope-badge"
        );

        scopeBadge.dataset.scope =
            documentData.scope;

        scopeBadge.textContent =
            documentData.scope === "personal"
                ? "Personal"
                : "Company";


        const downloadButton = card.querySelector(
            ".documents-download-button"
        );

        downloadButton.setAttribute(
            "aria-label",
            `Download ${documentData.title}`
        );

        downloadButton.addEventListener(
            "click",
            async () => {

                downloadButton.disabled = true;

                showError("");

                const label =
                    downloadButton.querySelector("span");

                label.textContent = "Downloading...";

                try {

                    await downloadDocument(

                        documentData.id,

                        documentData.original_filename ||
                            "document.pdf"

                    );

                } catch (error) {

                    handleError(error);

                } finally {

                    downloadButton.disabled = false;

                    label.textContent = "Download";
                }
            }
        );

        return card;
    }


    /* Document Search and Pagination */

    async function loadDocuments(append = false) {

        if (append && loading) return;

        const version = ++requestVersion;

        loading = true;

        loadMore.disabled = true;

        if (!append) {

            offset = 0;

            loadMore.hidden = true;

            resultCount.textContent = "";

            documentList.textContent =
                "Loading documents...";
        }

        try {

            const response = await getDocuments({

                search: searchInput.value.trim(),

                scope:
                    selectedScope === "all"
                        ? undefined
                        : selectedScope,

                category_id:
                    categoryFilter.value || undefined,

                limit: pageSize,

                offset

            });

            if (
                !page.isConnected ||
                version !== requestVersion
            ) {
                return;
            }

            if (!Array.isArray(response.documents)) {

                throw new Error(
                    "Unexpected document response."
                );
            }

            const documents = response.documents;

            if (!append) {

                documentList.replaceChildren();
            }

            if (!documents.length && !append) {

                const empty =
                    document.createElement("div");

                empty.className =
                    "documents-empty-state";

                empty.innerHTML = `
                    ${getIcon("documents")}
                    <h3>No matching documents</h3>
                    <p>
                        Try a different search or category.
                    </p>
                `;

                documentList.append(empty);
            }

            documents.forEach(documentData => {

                documentList.append(
                    createDocumentCard(documentData)
                );
            });

            offset += documents.length;

            resultCount.textContent =
                `${offset} of ${response.total_count} documents`;

            loadMore.hidden = !response.has_more;

        } catch (error) {

            if (version === requestVersion) {

                if (!append) {

                    documentList.textContent =
                        "Unable to load documents.";
                }

                handleError(error);
            }

        } finally {

            if (version === requestVersion) {

                loading = false;

                loadMore.disabled = false;
            }
        }
    }


    /* Scope Tabs */

    tabs.forEach(tab => {

        tab.addEventListener("click", () => {

            clearTimeout(searchTimer);

            selectedScope = tab.dataset.scope;

            tabs.forEach(item => {

                const active = item === tab;

                item.classList.toggle(
                    "active",
                    active
                );

                item.setAttribute(
                    "aria-pressed",
                    String(active)
                );
            });

            renderCategories();

            showError("");

            loadDocuments();
        });
    });


    /* Search */

    searchInput.addEventListener("input", () => {

        clearTimeout(searchTimer);

        searchTimer = setTimeout(() => {

            if (!page.isConnected) return;

            showError("");

            loadDocuments();

        }, 300);
    });


    /* Category Filter */

    categoryFilter.addEventListener("change", () => {

        clearTimeout(searchTimer);

        showError("");

        loadDocuments();
    });


    /* Refresh */

    refreshButton.addEventListener(
        "click",
        async () => {

            refreshButton.disabled = true;

            clearTimeout(searchTimer);

            showError("");

            try {

                await loadCategories();

                await Promise.all([

                    loadStatistics(),

                    loadDocuments()

                ]);

            } finally {

                refreshButton.disabled = false;
            }
        }
    );


    /* Pagination */

    loadMore.addEventListener("click", () => {

        loadDocuments(true);
    });


    /* Initialize */

    async function initialize() {

        await Promise.all([

            loadCategories(),

            loadStatistics(),

            loadDocuments()

        ]);
    }


    content.replaceChildren(page);

    initialize();
}
