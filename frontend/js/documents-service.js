import { api } from "./api.js";


export async function getDocumentCategories(scope = null) {

    const params = new URLSearchParams();

    if (scope) {
        params.set("scope", scope);
    }

    const query = params.toString();

    return api.get(
        query
            ? `/documents/categories?${query}`
            : "/documents/categories"
    );
}


export async function getDocuments(filters = {}) {

    const params = new URLSearchParams();

    if (filters.search?.trim()) {
        params.set("search", filters.search.trim());
    }

    if (filters.scope) {
        params.set("scope", filters.scope);
    }

    if (filters.category_id) {
        params.set(
            "category_id",
            String(filters.category_id)
        );
    }

    params.set(
        "limit",
        String(filters.limit ?? 20)
    );

    params.set(
        "offset",
        String(filters.offset ?? 0)
    );

    return api.get(`/documents?${params}`);
}


export async function downloadDocument(
    documentId,
    filename = "document.pdf"
) {

    if (
        !Number.isSafeInteger(documentId) ||
        documentId <= 0
    ) {
        throw new Error("Invalid document ID.");
    }

    const blob = await api.get(
        `/documents/${documentId}/download`
    );

    if (!(blob instanceof Blob)) {
        throw new Error("Invalid document response.");
    }

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download = filename.replace(
        /[\\/:*?"<>|]/g,
        "_"
    );

    document.body.append(link);

    try {

        link.click();

    } finally {

        link.remove();

        setTimeout(() => {
            URL.revokeObjectURL(url);
        }, 30000);
    }
}


export async function uploadDocument(data) {

    if (!(data.file instanceof File)) {
        throw new Error("Please select a PDF file.");
    }

    const formData = new FormData();

    formData.append("title", data.title);

    formData.append(
        "description",
        data.description || ""
    );

    formData.append(
        "category_id",
        String(data.category_id)
    );

    formData.append("scope", data.scope);

    if (data.owner_id != null) {

        formData.append(
            "owner_id",
            String(data.owner_id)
        );
    }

    formData.append("file", data.file);

    return api.post("/documents/upload", formData);
}


export function formatFileSize(bytes) {

    if (
        !Number.isFinite(bytes) ||
        bytes < 0
    ) {
        return "--";
    }

    if (bytes < 1024) {
        return `${bytes} B`;
    }

    if (bytes < 1024 * 1024) {
        return `${(bytes / 1024).toFixed(1)} KB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}


export function formatDocumentDate(value) {

    if (!value) return "--";

    let normalized = value.replace(" ", "T");

    if (!/(Z|[+-]\d{2}:\d{2})$/i.test(normalized)) {
        normalized += "Z";
    }

    const date = new Date(normalized);

    if (Number.isNaN(date.getTime())) {
        return "--";
    }

    return date.toLocaleDateString("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        timeZone: "Europe/Berlin"
    });
}
