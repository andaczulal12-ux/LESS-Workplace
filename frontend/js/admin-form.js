import {
    createEmployee,
    updateEmployee,
    getAdminOptions,
    getAssignableRoles,
    canEditEmployee
} from "./admin-service.js";


export async function openEmployeeForm(employee = null, onSaved = () => {}) {

    if (employee && !canEditEmployee(employee)) {
        return;
    }

    const editing = Boolean(employee);

    const dialog = document.createElement("dialog");

    dialog.className = "admin-employee-dialog";

    dialog.innerHTML = `
        <form class="admin-employee-form">

            <div class="admin-form-header">

                <h2></h2>

                <button
                    type="button"
                    class="admin-form-close"
                    aria-label="Close"
                >&#215;</button>

            </div>

            <div class="admin-form-fields">

                <label>
                    Full name
                    <input name="full_name" required maxlength="100">
                </label>

                <label>
                    Email address
                    <input name="email" type="email" required maxlength="254">
                </label>

                <label>
                    Position
                    <input name="position" required minlength="2" maxlength="100">
                </label>

                <label>
                    Account role
                    <select name="role_id" required></select>
                </label>

                <label>
                    Department
                    <select name="department_id" required></select>
                </label>

                <label class="admin-password-field">
                    Initial password
                    <input
                        name="password"
                        type="password"
                        autocomplete="new-password"
                        minlength="12"
                        maxlength="128"
                        required
                    >
                </label>

            </div>

            <p class="admin-form-feedback" role="alert"></p>

            <div class="admin-form-actions">

                <button type="button" class="admin-form-cancel">
                    Cancel
                </button>

                <button type="submit" class="admin-form-submit">
                    Save
                </button>

            </div>

        </form>
    `;

    document.body.append(dialog);

    const form = dialog.querySelector("form");
    const fields = form.elements;
    const submit = dialog.querySelector(".admin-form-submit");
    const feedback = dialog.querySelector(".admin-form-feedback");

    dialog.querySelector("h2").textContent =
        editing ? "Edit employee" : "Create employee";

    submit.textContent =
        editing ? "Save changes" : "Create employee";

    submit.disabled = true;

    dialog.addEventListener("close", () => {
        dialog.remove();
    });

    dialog.querySelector(".admin-form-close")
        .addEventListener("click", () => dialog.close());

    dialog.querySelector(".admin-form-cancel")
        .addEventListener("click", () => dialog.close());

    if (editing) {

        fields.full_name.value = employee.full_name;
        fields.email.value = employee.email;
        fields.position.value = employee.position;

        fields.full_name.readOnly = true;
        fields.email.readOnly = true;

        fields.password.required = false;
        fields.password.disabled = true;

        dialog.querySelector(".admin-password-field").hidden = true;
    }

    dialog.showModal();

    try {

        const options = await getAdminOptions();

        if (!dialog.isConnected) return;

        const roles = getAssignableRoles(options.roles);

        for (const role of roles) {

            const option = new Option(role.name, role.id);

            option.selected =
                editing && role.name === employee.role;

            fields.role_id.add(option);
        }

        for (const department of options.departments) {

            const option = new Option(
                department.name,
                department.id
            );

            option.selected =
                editing && department.name === employee.department;

            fields.department_id.add(option);
        }

        if (!editing) {

            const defaultRole = roles.find(
                role => role.name === "Employee"
            );

            if (defaultRole) {
                fields.role_id.value = defaultRole.id;
            }
        }

        submit.disabled = false;

    } catch (error) {

        feedback.textContent =
            error.message || "Unable to load account options.";

        return;
    }

    form.addEventListener("submit", async event => {

        event.preventDefault();

        submit.disabled = true;
        feedback.textContent = "";

        const data = {

            position: fields.position.value.trim(),

            role_id: Number(fields.role_id.value),

            department_id: Number(fields.department_id.value)
        };

        try {

            if (editing) {

                await updateEmployee(employee.id, data);

            } else {

                await createEmployee({

                    ...data,

                    full_name: fields.full_name.value.trim(),

                    email: fields.email.value.trim(),

                    password: fields.password.value
                });
            }

            fields.password.value = "";

            dialog.close();

            await onSaved();

        } catch (error) {

            feedback.textContent =
                error.message || "Unable to save employee.";

        } finally {

            submit.disabled = false;
        }
    });
}
