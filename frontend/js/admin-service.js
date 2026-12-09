import { api } from "./api.js";


export async function getAdminUsers() {

    const response = await api.get("/admin/users");

    const users = Array.isArray(response)
        ? response
        : response.users;

    if (!Array.isArray(users)) {
        throw new Error("Unexpected user response.");
    }

    return users;
}


export function filterAdminUsers(
    users,
    filters = {}
) {

    const search = (
        filters.search || ""
    ).trim().toLowerCase();

    return users.filter(user => {

        const searchableText = [
            user.full_name,
            user.email,
            user.position,
            user.department,
            user.role
        ].filter(Boolean).join(" ").toLowerCase();

        const matchesSearch =
            !search ||
            searchableText.includes(search);

        const matchesRole =
            !filters.role ||
            user.role === filters.role;

        const matchesDepartment =
            !filters.department ||
            user.department === filters.department;

        return (
            matchesSearch &&
            matchesRole &&
            matchesDepartment
        );
    });
}


export function getAdminStatistics(users) {

    const roles = new Set(
        users.map(user => user.role).filter(Boolean)
    );

    const departments = new Set(
        users.map(user => user.department).filter(Boolean)
    );

    return {
        totalUsers: users.length,
        totalRoles: roles.size,
        totalDepartments: departments.size
    };
}
