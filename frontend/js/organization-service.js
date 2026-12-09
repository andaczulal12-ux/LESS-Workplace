import { api } from "./api.js";

export async function getOrganization() {
    const employees = await api.get("/organization");

    if (!Array.isArray(employees)) {
        throw new Error("Invalid organization response.");
    }

    return employees;
}

export function buildOrganizationTree(employees) {
    const nodes = new Map();
    const roots = [];

    employees.forEach(employee => {
        nodes.set(employee.id, {
            ...employee,
            children: []
        });
    });

    nodes.forEach(employee => {
        if (employee.manager_id == null) {
            roots.push(employee);
        } else {
            const manager = nodes.get(employee.manager_id);

            if (!manager) {
                throw new Error("Manager not found.");
            }

            manager.children.push(employee);
        }
    });

    const visited = new Set();

    function validate(node) {
        if (visited.has(node.id)) {
            throw new Error("Invalid organization hierarchy.");
        }

        visited.add(node.id);
        node.children.forEach(validate);
    }

    roots.forEach(validate);

    if (visited.size !== nodes.size) {
        throw new Error("Circular organization hierarchy.");
    }

    return roots;
}
