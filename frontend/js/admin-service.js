import { api } from "./api.js";

export function getAdminUsers() {
    return api.get("/admin/users");
}

export function getAdminOptions() {
    return api.get("/admin/options");
}

export function createEmployee(data) {
    return api.post("/admin/users", data);
}

export function updateEmployee(employeeId, data) {
    return api.patch(`/admin/users/${employeeId}`, data);
}

export function filterAdminUsers(users, search = "") {

    const query = search.trim().toLowerCase();

    return users.filter(user => [

        user.full_name,
        user.email,
        user.position,
        user.role,
        user.department

    ].some(value =>
        String(value || "").toLowerCase().includes(query)
    ));
}

export function getAdminStatistics(users) {

    return {
        total: users.length,

        employees: users.filter(
            user => user.role === "Employee"
        ).length,

        managers: users.filter(
            user => ["Manager", "HR Manager"].includes(user.role)
        ).length,

        departments: new Set(
            users.map(user => user.department)
        ).size
    };
}

export function getAssignableRoles(roles) {

    return roles.filter(role =>
        ["Employee", "Manager", "HR Manager"].includes(role.name)
    );
}

export function canEditEmployee(employee) {

    return ["Employee", "Manager", "HR Manager"]
        .includes(employee.role);
}
