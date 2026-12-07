from fastapi import HTTPException


ROLE_PERMISSIONS = {

    "CEO": {

        "view_company_overview",
        "view_all_departments",
        "view_company_work_hours",
        "view_all_customer_emails",
        "manage_email_priority",
        "assign_email_department"

    },

    "Manager": {

        "view_department",
        "manage_team",
        "view_team_work_hours",
        "manage_email_priority"

    },

    "HR Manager": {

        "manage_employee_documents",
        "view_employee_records",
        "manage_email_priority"

    },

    "IT Admin": {

        "manage_users",
        "manage_roles",
        "manage_system"

    },

    "Employee": set()

}


COMMON_PERMISSIONS = {

    "view_own_profile",
    "view_employee_directory",
    "send_messages",
    "view_own_documents",
    "view_own_work_hours",
    "manage_own_work_hours",
    "view_own_earnings",
    "use_ai_assistant",
    "view_department_emails"

}


def get_permissions(role: str) -> set:

    if role not in ROLE_PERMISSIONS:

        return set()

    return COMMON_PERMISSIONS | ROLE_PERMISSIONS[role]


def check_permission(user: dict, permission: str):

    permissions = get_permissions(user["role"])

    if permission not in permissions:

        raise HTTPException(
            status_code=403,
            detail="You do not have permission for this action"
        )