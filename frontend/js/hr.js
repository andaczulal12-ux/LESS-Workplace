import {
    getHREmployees,
    getHRCategories,
    uploadHRDocument
} from "./hr-service.js";

import { getIcon } from "./navigation.js";
import { logout } from "./auth.js";
import { formatFileSize } from "./documents-service.js";


export function renderHR(content, currentUser) {

    const page = document.createElement("section");

    page.className = "hr-page";

    page.innerHTML = `
        <div class="hr-page-heading">

            <div class="welcome-eyebrow">
                HUMAN RESOURCES
            </div>

            <h1>HR Center</h1>

            <p>
                Manage employee documents and workplace records.
            </p>

        </div>

        <div class="hr-overview-grid">

            <div class="glass-card hr-overview-card">

                <div class="hr-overview-icon">
                    ${getIcon("people")}
                </div>

                <span>Employees</span>

                <strong data-value="employee-count">
                    --
                </strong>

            </div>

            <div class="glass-card hr-overview-card">

                <div class="hr-overview-icon">
                    ${getIcon("documents")}
                </div>

                <span>Document categories</span>

                <strong data-value="category-count">
                    --
                </strong>

            </div>

            <div class="glass-card hr-overview-card">

                <div class="hr-overview-icon">
                    ${getIcon("hr")}
                </div>

                <span>Access level</span>

                <strong>HR Manager</strong>

            </div>

        </div>

        <div class="glass-card hr-upload-card">

            <div class="hr-card-heading">

                <h2>Upload a document</h2>

                <p>
                    Add a personal document or share
                    a document with the entire company.
                </p>

            </div>

            <form class="hr-upload-form">

                <fieldset class="hr-scope-fieldset">

                    <legend>Document scope</legend>

                    <div class="hr-scope-options">

                        <label class="hr-scope-option active">

                            <input
                                type="radio"
                                name="scope"
                                value="personal"
                                checked
                            >

                            ${getIcon("people")}

                            <strong>Personal document</strong>

                            <span>
                                For a specific employee
                            </span>

                        </label>

                        <label class="hr-scope-option">

                            <input
                                type="radio"
                                name="scope"
                                value="company"
                            >

                            ${getIcon("organization")}

                            <strong>Company document</strong>

                            <span>
                                For all employees
                            </span>

                        </label>

                    </div>

                </fieldset>

                <div class="hr-field hr-employee-field">

                    <label for="hr-employee">
                        Select employee
                    </label>

                    <select id="hr-employee" required>

                        <option value="">
                            Loading employees...
                        </option>

                    </select>

                </div>

                <div class="hr-field">

                    <label for="hr-title">
                        Document title
                    </label>

                    <input
                        id="hr-title"
                        type="text"
                        maxlength="200"
                        placeholder="e.g. December Payslip 2026"
                        required
                    >

                </div>

                <div class="hr-field">

                    <label for="hr-category">
                        Category
                    </label>

                    <select id="hr-category" required>

                        <option value="">
                            Loading categories...
                        </option>

                    </select>

                </div>

                <div class="hr-field">

                    <label for="hr-description">
                        Description (optional)
                    </label>

                    <textarea
                        id="hr-description"
                        rows="4"
                        maxlength="1000"
                        placeholder="Add a short document description..."
                    ></textarea>

                </div>

                <div class="hr-field">

                    <label for="hr-file">
                        PDF document
                    </label>

                    <label
                        for="hr-file"
                        class="hr-file-picker"
                    >

                        <svg
                            width="40"
                            height="40"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            stroke-width="1.5"
                            stroke-linecap="round"
                            stroke-linejoin="round"
                            aria-hidden="true"
                        >
                            <path d="M12 16V4"></path>
                            <path d="m7 9 5-5 5 5"></path>
                            <path d="M4 16v4h16v-4"></path>
                        </svg>

                        <strong>Choose a PDF file</strong>

                        <span>
                            PDF only - Maximum 10 MB
                        </span>

                    </label>

                    <input
                        id="hr-file"
                        type="file"
                        accept=".pdf,application/pdf"
                        required
                    >

                    <div
                        class="hr-selected-file"
                        hidden
                    >

                        ${getIcon("documents")}

                        <div class="hr-file-details">

                            <strong></strong>

                            <span></span>

                        </div>

                        <button
                            type="button"
                            class="hr-remove-file"
                        >
                            Remove
                        </button>

                    </div>

                </div>

                <div
                    class="hr-feedback"
                    role="status"
                    aria-live="polite"
                    hidden
                ></div>

                <div class="hr-form-actions">

                    <button
                        type="reset"
                        class="hr-secondary-button"
                    >
                        Clear form
                    </button>

                    <button id="guide-upload-document"
                        type="submit"
                        class="hr-primary-button"
                        disabled
                    >
                        Upload document
                    </button>

                </div>

            </form>

        </div>

        <div class="glass-card hr-security-card">

            ${getIcon("documents")}

            <div>

                <h3>Document privacy</h3>

                <p>
                    Personal documents are available only
                    to their authorized owner. Company
                    documents are available to employees
                    with document access.
                </p>

            </div>

        </div>
    `;


    const form = page.querySelector(".hr-upload-form");

    const employeeField = page.querySelector(
        ".hr-employee-field"
    );

    const employeeSelect = page.querySelector(
        "#hr-employee"
    );

    const categorySelect = page.querySelector(
        "#hr-category"
    );

    const titleInput = page.querySelector("#hr-title");

    const descriptionInput = page.querySelector(
        "#hr-description"
    );

    const fileInput = page.querySelector("#hr-file");

    const selectedFile = page.querySelector(
        ".hr-selected-file"
    );

    const feedback = page.querySelector(".hr-feedback");

    const submitButton = page.querySelector(
        ".hr-primary-button"
    );

    const resetButton = page.querySelector(
        ".hr-secondary-button"
    );

    const removeFileButton = page.querySelector(
        ".hr-remove-file"
    );


    let employees = [];

    let categories = [];

    let selectedScope = "personal";

    let initialized = false;

    let uploading = false;


    function showFeedback(message, type = "error") {

        feedback.textContent = message;

        feedback.dataset.type = type;

        feedback.hidden = !message;
    }


    function handleError(error) {

        if (!page.isConnected) return;

        if (error.status === 401) {

            logout();

            return;
        }

        showFeedback(
            error.message || "Unable to complete request."
        );
    }


    /* Employees */

    function renderEmployees() {

        employeeSelect.replaceChildren(
            new Option("Select an employee", "")
        );

        employees.forEach(employee => {

            employeeSelect.append(
                new Option(
                    `${employee.full_name} - ${employee.department}`,
                    String(employee.id)
                )
            );
        });

        page.querySelector(
            '[data-value="employee-count"]'
        ).textContent = employees.length;
    }


    /* Categories */

    function renderCategories() {

        categorySelect.replaceChildren(
            new Option("Select a category", "")
        );

        categories
            .filter(category =>
                category.scope === selectedScope
            )
            .forEach(category => {

                categorySelect.append(
                    new Option(
                        category.name,
                        String(category.id)
                    )
                );
            });
    }


    /* Scope Selection */

    function updateScope() {

        selectedScope = form.querySelector(
            'input[name="scope"]:checked'
        ).value;

        employeeField.hidden =
            selectedScope !== "personal";

        employeeSelect.required =
            selectedScope === "personal";

        if (selectedScope === "company") {

            employeeSelect.value = "";
        }

        page.querySelectorAll(
            ".hr-scope-option"
        ).forEach(option => {

            option.classList.toggle(
                "active",
                option.querySelector("input").checked
            );
        });

        renderCategories();
    }


    form.querySelectorAll(
        'input[name="scope"]'
    ).forEach(input => {

        input.addEventListener("change", () => {

            showFeedback("");

            updateScope();
        });
    });


    /* File Selection */

    function updateSelectedFile() {

        const file = fileInput.files[0];

        selectedFile.hidden = !file;

        if (!file) return;

        selectedFile.querySelector(
            ".hr-file-details strong"
        ).textContent = file.name;

        selectedFile.querySelector(
            ".hr-file-details span"
        ).textContent = formatFileSize(file.size);
    }


    fileInput.addEventListener("change", () => {

        showFeedback("");

        const file = fileInput.files[0];

        if (file) {

            if (
                !file.name.toLowerCase().endsWith(".pdf") ||
                file.size === 0 ||
                file.size > 10 * 1024 * 1024
            ) {

                fileInput.value = "";

                showFeedback(
                    "Please select a valid PDF file up to 10 MB."
                );
            }
        }

        updateSelectedFile();
    });


    removeFileButton.addEventListener("click", () => {

        fileInput.value = "";

        updateSelectedFile();

        showFeedback("");
    });


    /* Upload State */

    function setUploading(value) {

        uploading = value;

        form.querySelectorAll(
            "input, select, textarea, button"
        ).forEach(element => {

            element.disabled = value;
        });

        submitButton.disabled =
            value || !initialized;

        submitButton.textContent = value
            ? "Uploading..."
            : "Upload document";
    }


    /* Form Reset */

    form.addEventListener("reset", event => {

        if (uploading) {

            event.preventDefault();

            return;
        }

        setTimeout(() => {

            updateScope();

            updateSelectedFile();

            showFeedback("");

        }, 0);
    });


    /* Document Upload */

    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (!initialized || uploading) return;

        if (!form.reportValidity()) return;

        const data = {

            title: titleInput.value.trim(),

            description: descriptionInput.value.trim(),

            scope: selectedScope,

            category_id: Number(categorySelect.value),

            owner_id:
                selectedScope === "personal"
                    ? Number(employeeSelect.value)
                    : null,

            file: fileInput.files[0]

        };

        showFeedback("");

        setUploading(true);

        try {

            await uploadHRDocument(data);

            if (!page.isConnected) return;

            titleInput.value = "";

            descriptionInput.value = "";

            fileInput.value = "";

            categorySelect.value = "";

            employeeSelect.value = "";

            updateSelectedFile();

            showFeedback(
                "Document uploaded successfully.",
                "success"
            );

        } catch (error) {

            handleError(error);

        } finally {

            setUploading(false);
        }
    });


    /* Initialize */

    async function initialize() {

        try {

            const [
                employeeResponse,
                personalResponse,
                companyResponse
            ] = await Promise.all([

                getHREmployees(),

                getHRCategories("personal"),

                getHRCategories("company")

            ]);

            if (!page.isConnected) return;

            employees = Array.isArray(employeeResponse)
                ? employeeResponse
                : employeeResponse.employees;

            const personalCategories =
                Array.isArray(personalResponse)
                    ? personalResponse
                    : personalResponse.categories;

            const companyCategories =
                Array.isArray(companyResponse)
                    ? companyResponse
                    : companyResponse.categories;

            if (
                !Array.isArray(employees) ||
                !Array.isArray(personalCategories) ||
                !Array.isArray(companyCategories)
            ) {

                throw new Error(
                    "Unexpected HR data response."
                );
            }

            categories = [
                ...personalCategories,
                ...companyCategories
            ];

            renderEmployees();

            updateScope();

            page.querySelector(
                '[data-value="category-count"]'
            ).textContent = categories.length;

            initialized = true;

            submitButton.disabled = false;

        } catch (error) {

            handleError(error);
        }
    }


    content.replaceChildren(page);

    initialize();
}
