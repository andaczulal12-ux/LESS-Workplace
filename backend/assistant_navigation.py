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
        "page_name": "your working hours",
        "path": "/time",
        "target_id": "nav-time",
        "permission": "view_own_work_hours"
    },
    "earnings": {
        "page_name": "your earnings",
        "path": "/earnings",
        "target_id": "nav-earnings",
        "permission": "view_own_earnings"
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
    },
    "search_button": {
        "page_name": "the workspace search bar",
        "path": None,
        "target_id": "header-search",
        "permission": "view_own_profile"
    },
    "notifications_button": {
        "page_name": "the notifications button",
        "path": None,
        "target_id": "header-notifications",
        "permission": "view_department_emails"
    },
    "profile_button": {
        "page_name": "the profile button",
        "path": None,
        "target_id": "header-profile",
        "permission": "view_own_profile"
    }
}


NAVIGATION_TARGETS.update({'attach_file_button': {'page_name': 'the Attach File button',
                        'path': '/messages',
                        'permission': 'send_messages',
                        'target_id': 'guide-attach-file'},
 'change_password_button': {'page_name': 'the password settings',
                            'path': '/profile',
                            'permission': 'view_own_profile',
                            'target_id': 'current-password'},
 'clock_in_button': {'page_name': 'the Clock In button',
                     'path': '/time',
                     'permission': 'manage_own_work_hours',
                     'target_id': 'guide-clock-in'},
 'clock_out_button': {'page_name': 'the Clock Out button',
                      'path': '/time',
                      'permission': 'manage_own_work_hours',
                      'target_id': 'guide-clock-out'},
 'dark_mode_button': {'page_name': 'the Dark Mode button',
                      'path': '/profile',
                      'permission': 'view_own_profile',
                      'target_id': 'guide-dark-mode'},
 'edit_name_button': {'page_name': 'the name field',
                      'path': '/profile',
                      'permission': 'view_own_profile',
                      'target_id': 'profile-name'},
 'end_break_button': {'page_name': 'the End Break button',
                      'path': '/time',
                      'permission': 'manage_own_work_hours',
                      'target_id': 'guide-end-break'},
 'light_mode_button': {'page_name': 'the Light Mode button',
                       'path': '/profile',
                       'permission': 'view_own_profile',
                       'target_id': 'guide-light-mode'},
 'logout_button': {'page_name': 'the Sign Out button',
                   'path': '/profile',
                   'permission': 'view_own_profile',
                   'target_id': 'guide-logout'},
 'new_chat_button': {'page_name': 'the New Conversation button',
                     'path': '/messages',
                     'permission': 'send_messages',
                     'target_id': 'guide-new-chat'},
 'send_message_button': {'page_name': 'the Send Message button',
                         'path': '/messages',
                         'permission': 'send_messages',
                         'target_id': 'guide-send-message'},
 'start_break_button': {'page_name': 'the Start Break button',
                        'path': '/time',
                        'permission': 'manage_own_work_hours',
                        'target_id': 'guide-start-break'},
 'upload_document_button': {'page_name': 'the Upload Document button',
                            'path': '/hr',
                            'permission': 'manage_employee_documents',
                            'target_id': 'guide-upload-document'}})



NAVIGATION_TARGETS["profile_photo_button"] = {
    "page_name": "the profile photo upload button",
    "path": "/profile",
    "target_id": "guide-profile-photo",
    "permission": "view_own_profile"
}


def get_navigation(
    current_user: dict,
    target: str
) -> dict:

    if target not in NAVIGATION_TARGETS:
        raise ValueError("Invalid navigation target.")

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
