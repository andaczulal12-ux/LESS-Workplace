import { getProfilePhoto } from "./profile-service.js";

export function getInitials(fullName = "") {

    return fullName
        .trim()
        .split(/\s+/)
        .filter(Boolean)
        .slice(0, 2)
        .map(word => word[0])
        .join("")
        .toUpperCase() || "?";
}


export async function renderAvatar(element, user) {

    if (!element || !user) return;

    const name = user.full_name || user.name || "";

    element.classList.add("less-avatar");

    element.textContent = getInitials(name);

    element.setAttribute("aria-label", name || "User");

    const requestId = Symbol();

    element.lessAvatarRequest = requestId;

    if (!user.profile_image || !user.id) return;

    try {

        const blob = await getProfilePhoto(user.id);

        if (
            !element.isConnected ||
            element.lessAvatarRequest !== requestId
        ) {
            return;
        }

        if (!(blob instanceof Blob)) return;

        const url = URL.createObjectURL(blob);

        const image = document.createElement("img");

        image.alt = name;

        image.className = "less-avatar-image";

        image.onload = () => {

            URL.revokeObjectURL(url);

            if (
                element.isConnected &&
                element.lessAvatarRequest === requestId
            ) {
                element.replaceChildren(image);
            }
        };

        image.onerror = () => {
            URL.revokeObjectURL(url);
        };

        image.src = url;

    } catch {

        // Keep initials when the photo is unavailable.
    }
}
