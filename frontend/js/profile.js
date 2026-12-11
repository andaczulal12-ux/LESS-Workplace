import {
    updateProfile,
    changePassword,
    uploadProfilePhoto,
    getProfilePhoto
} from "./profile-service.js";

import { logout } from "./auth.js";


export function renderProfile(container, user) {

    const page = document.createElement("section");

    page.className = "editable-profile";

    page.innerHTML = `
        <div class="welcome-eyebrow">
            PERSONAL WORKSPACE
        </div>

        <h1>Personal profile</h1>

        <p>Manage your personal information and account security.</p>

        <article class="glass-card profile-edit-card">

            <h2>Personal information</h2>

            <div class="profile-photo-row">

                <div class="profile-edit-avatar"></div>

                <div>
                    <h3 class="profile-display-name"></h3>
                    <p class="profile-display-position"></p>

                    <label id="guide-profile-photo" class="profile-photo-button">
                        Change photo

                        <input
                            id="profile-photo-input"
                            type="file"
                            accept="image/jpeg,image/png,image/webp"
                            hidden
                        >
                    </label>

                    <small>JPG, PNG, WebP - Max. 5 MB</small>
                </div>

            </div>

            <form id="profile-edit-form">

                <div class="profile-fields">

                    <label>
                        Full name
                        <input id="profile-name" required maxlength="100">
                    </label>

                    <label>
                        Email address
                        <input id="profile-email" readonly>
                    </label>

                    <label>
                        Department
                        <input id="profile-department" readonly>
                    </label>

                    <label>
                        Position
                        <input id="profile-position" readonly>
                    </label>

                    <label>
                        Account role
                        <input id="profile-role" readonly>
                    </label>

                    <label>
                        Employee ID
                        <input id="profile-id" readonly>
                    </label>

                </div>

                <p id="profile-feedback" role="status"></p>

                <button class="profile-save-button" type="submit">
                    Save changes
                </button>

            </form>

        </article>

        <article class="glass-card profile-edit-card">

            <h2>Change password</h2>

            <p>Keep your account secure.</p>

            <form id="profile-password-form">

                <div class="profile-fields">

                    <label>
                        Current password
                        <input
                            id="current-password"
                            type="password"
                            autocomplete="current-password"
                            required
                            maxlength="128"
                        >
                    </label>

                    <label>
                        New password
                        <input
                            id="new-password"
                            type="password"
                            autocomplete="new-password"
                            required
                            minlength="12"
                            maxlength="128"
                        >
                    </label>

                    <label>
                        Confirm new password
                        <input
                            id="confirm-password"
                            type="password"
                            autocomplete="new-password"
                            required
                            minlength="12"
                            maxlength="128"
                        >
                    </label>

                </div>

                <small>
                    Use at least 12 characters.
                    Changing your password ends all existing sessions.
                </small>

                <p id="password-feedback" role="status"></p>

                <button class="profile-save-button" type="submit">
                    Update password
                </button>

            </form>

        </article>
    `;

    container.append(page);

    const find = selector => page.querySelector(selector);

    const avatar = find(".profile-edit-avatar");

    function showInitials() {
        avatar.textContent = user.full_name
            .split(/\s+/)
            .slice(0, 2)
            .map(word => word[0])
            .join("")
            .toUpperCase();
    }

    function feedback(selector, message, error = false) {
        const element = find(selector);

        element.textContent = message;

        element.className = error
            ? "profile-error"
            : "profile-success";
    }

    async function loadPhoto() {

        try {
            const blob = await getProfilePhoto(user.id);

            if (!page.isConnected) return;

            const url = URL.createObjectURL(blob);
            const image = document.createElement("img");

            image.alt = "Profile photo";

            image.onload = () => URL.revokeObjectURL(url);

            image.onerror = () => {
                URL.revokeObjectURL(url);
                showInitials();
            };

            image.src = url;

            avatar.replaceChildren(image);

        } catch {
            showInitials();
        }
    }

    showInitials();

    find(".profile-display-name").textContent = user.full_name;

    find(".profile-display-position").textContent = user.position;

    find("#profile-name").value = user.full_name;
    find("#profile-email").value = user.email;
    find("#profile-department").value = user.department;
    find("#profile-position").value = user.position;
    find("#profile-role").value = user.role;
    find("#profile-id").value = user.id;

    if (user.profile_image) {
        loadPhoto();
    }

    find("#profile-edit-form").addEventListener(
        "submit",
        async event => {

            event.preventDefault();

            const button = event.submitter;

            button.disabled = true;

            try {

                await updateProfile(
                    find("#profile-name").value
                );

                window.location.reload();

            } catch (error) {

                feedback(
                    "#profile-feedback",
                    error.message || "Unable to update profile.",
                    true
                );

            } finally {

                button.disabled = false;
            }
        }
    );

    find("#profile-photo-input").addEventListener(
        "change",
        async event => {

            const input = event.target;
            const file = input.files[0];

            if (!file) return;

            if (file.size > 5 * 1024 * 1024) {

                feedback(
                    "#profile-feedback",
                    "Image must not exceed 5 MB.",
                    true
                );

                input.value = "";
                return;
            }

            input.disabled = true;

            try {

                await uploadProfilePhoto(file);

                window.location.reload();

            } catch (error) {

                feedback(
                    "#profile-feedback",
                    error.message || "Photo upload failed.",
                    true
                );

            } finally {

                input.disabled = false;
                input.value = "";
            }
        }
    );

    find("#profile-password-form").addEventListener(
        "submit",
        async event => {

            event.preventDefault();

            const current = find("#current-password").value;
            const password = find("#new-password").value;
            const confirmation = find("#confirm-password").value;

            if (password !== confirmation) {

                feedback(
                    "#password-feedback",
                    "Passwords do not match.",
                    true
                );

                return;
            }

            const button = event.submitter;

            button.disabled = true;

            try {

                await changePassword(current, password);

                logout();

            } catch (error) {

                feedback(
                    "#password-feedback",
                    error.message || "Password update failed.",
                    true
                );

            } finally {

                button.disabled = false;
            }
        }
    );
}
