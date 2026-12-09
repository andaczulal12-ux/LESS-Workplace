
function getInitials(name) {
    return String(name || "Guest")
        .trim()
        .split(/\s+/)
        .slice(0, 2)
        .map(part => part.charAt(0).toUpperCase())
        .join("");
}


function createProfileField(label, value) {
    const field = document.createElement("div");

    field.className = "profile-field";

    const fieldLabel = document.createElement("span");
    fieldLabel.className = "profile-field-label";
    fieldLabel.textContent = label;

    const fieldValue = document.createElement("strong");
    fieldValue.className = "profile-field-value";
    fieldValue.textContent = value ?? "Not available";

    field.append(fieldLabel, fieldValue);

    return field;
}


export function renderProfile(container, user) {
    const panel = document.createElement("section");

    panel.className = "glass-card profile-panel";

    panel.innerHTML = `
        <div class="profile-section-heading">
            <h2>My profile</h2>

            <p>Manage your personal workspace.</p>
        </div>

        <div class="profile-identity">

            <div class="profile-large-avatar"></div>

            <div class="profile-identity-info">

                <h3 class="profile-name"></h3>

                <p class="profile-position"></p>

                <span class="profile-role"></span>

            </div>

        </div>

        <div class="profile-divider"></div>

        <div class="profile-fields"></div>
    `;

    panel.querySelector(
        ".profile-large-avatar"
    ).textContent = getInitials(user.full_name);

    panel.querySelector(
        ".profile-name"
    ).textContent = user.full_name;

    panel.querySelector(
        ".profile-position"
    ).textContent = user.position;

    panel.querySelector(
        ".profile-role"
    ).textContent = user.role;

    const fields = panel.querySelector(
        ".profile-fields"
    );

    const employeeId = user.id != null
        ? String(user.id).padStart(3, "0")
        : "Not available";

    const profileData = [
        ["Full name", user.full_name],
        ["Email address", user.email],
        ["Department", user.department],
        ["Position", user.position],
        ["Account role", user.role],
        ["Employee ID", employeeId]
    ];

    profileData.forEach(([label, value]) => {
        fields.append(
            createProfileField(label, value)
        );
    });

    container.append(panel);
}
