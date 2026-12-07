from backend.permissions import check_permission


NAVIGATION_TARGETS = {

    "dashboard": {
        "page_name": "your dashboard",
        "path": "/dashboard",
        "target_id": "nav-dashboard",
        "permission": "view_own_profile"
    },

    "people": {
        "page_name": "the employee directory",
        "path": "/people",
        "target_id": "nav-people",
        "permission": "view_employee_directory"
    },

    "organization": {
        "page_name": "the organization chart",
        "path": "/organization",
        "target_id": "nav-organization",
        "permission": "view_employee_directory"
    },

    "messages": {
        "page_name": "your messages",
        "path": "/messages",
        "target_id": "nav-messages",
        "permission": "send_messages"
    },

    "inbox": {
        "page_name": "the Smart Inbox",
        "path": "/inbox",
        "target_id": "nav-inbox",
        "permission": "view_department_emails"
    },

    "time": {
        "page_name": "your working hours and earnings",
        "path": "/time",
        "target_id": "nav-time",
        "permission": "view_own_work_hours"
    },

    "documents": {
        "page_name": "your documents",
        "path": "/documents",
        "target_id": "nav-documents",
        "permission": "view_own_documents"
    },

    "profile": {
        "page_name": "your profile",
        "path": "/profile",
        "target_id": "nav-profile",
        "permission": "view_own_profile"
    }
}


def get_navigation(
    current_user: dict,
    target: str
) -> dict:

    if target not in NAVIGATION_TARGETS:

        raise ValueError(
            "Invalid navigation target."
        )

    navigation = NAVIGATION_TARGETS[target]

    check_permission(
        current_user,
        navigation["permission"]
    )

    return {
        "type": "navigation",
        "page_name": navigation["page_name"],
        "path": navigation["path"],
        "target_id": navigation["target_id"],
        "action": "point"
    }