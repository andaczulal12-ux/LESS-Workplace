import { getEmployees } from "./people-service.js";

import {
    getDocumentCategories,
    uploadDocument
} from "./documents-service.js";


export async function getHREmployees() {

    return getEmployees();
}


export async function getHRCategories(scope) {

    return getDocumentCategories(scope);
}


export async function uploadHRDocument(data) {

    if (!data.title?.trim()) {
        throw new Error("Please enter a document title.");
    }

    if (data.title.trim().length > 200) {
        throw new Error("Document title is too long.");
    }

    if (!["personal", "company"].includes(data.scope)) {
        throw new Error("Invalid document scope.");
    }

    if (
        !Number.isSafeInteger(data.category_id) ||
        data.category_id <= 0
    ) {
        throw new Error("Please select a category.");
    }

    if (
        data.scope === "personal" &&
        (
            !Number.isSafeInteger(data.owner_id) ||
            data.owner_id <= 0
        )
    ) {
        throw new Error("Please select an employee.");
    }

    if (!(data.file instanceof File)) {
        throw new Error("Please select a PDF file.");
    }

    if (!data.file.name.toLowerCase().endsWith(".pdf")) {
        throw new Error("Only PDF files are allowed.");
    }

    if (data.file.size === 0) {
        throw new Error("The selected file is empty.");
    }

    if (data.file.size > 10 * 1024 * 1024) {
        throw new Error("Maximum file size is 10 MB.");
    }

    return uploadDocument({
        title: data.title.trim(),
        description: data.description?.trim() || "",
        category_id: data.category_id,
        scope: data.scope,
        owner_id: data.scope === "personal"
            ? data.owner_id
            : null,
        file: data.file
    });
}
