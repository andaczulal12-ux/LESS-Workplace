from backend.employees import search_employees

from backend.permissions import check_permission


MAX_EMPLOYEE_RESULTS = 10


def find_employees(
    current_user: dict,
    search_query: str
) -> dict:

    check_permission(
        current_user,
        "view_employee_directory"
    )

    search_query = search_query.strip()

    if not search_query:
        raise ValueError(
            "Employee search query is required."
        )

    if len(search_query) > 200:
        raise ValueError(
            "Employee search query is too long."
        )

    employees = search_employees(
        search=search_query
    )

    results = []

    for employee in employees[:MAX_EMPLOYEE_RESULTS]:

        results.append({
            "id": employee["id"],
            "full_name": employee["full_name"],
            "position": employee["position"],
            "department": employee["department"],
            "email": employee["email"],
            "profile_image": employee["profile_image"]
        })

    return {
        "type": "employee_search",
        "query": search_query,
        "total_count": len(employees),
        "returned_count": len(results),
        "has_more": len(employees) > MAX_EMPLOYEE_RESULTS,
        "employees": results
    }