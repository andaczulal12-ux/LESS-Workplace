import { api } from "./api.js";

export async function getEmployees(filters = {}) {
    const params = new URLSearchParams();

    if (filters.search?.trim()) {
        params.set("search", filters.search.trim());
    }

    if (filters.department) {
        params.set("department", filters.department);
    }

    if (filters.position) {
        params.set("position", filters.position);
    }

    const query = params.toString();

    return api.get(
        query ? `/employees?${query}` : "/employees"
    );
}

export async function getEmployeeProfile(employeeId) {
    if (
        !Number.isSafeInteger(employeeId) ||
        employeeId <= 0
    ) {
        throw new Error("Invalid employee ID.");
    }

    return api.get(`/employees/${employeeId}`);
}
