import { api } from "./api.js";

export function updateProfile(fullName) {
    return api.patch("/profile/me", {
        full_name: fullName.trim()
    });
}

export function changePassword(currentPassword, newPassword) {
    return api.post("/profile/password", {
        current_password: currentPassword,
        new_password: newPassword
    });
}

export function uploadProfilePhoto(file) {
    const data = new FormData();
    data.append("file", file);

    return api.post("/profile/photo", data);
}

export function getProfilePhoto(employeeId) {
    return api.get(`/profile/photo/${employeeId}`);
}
