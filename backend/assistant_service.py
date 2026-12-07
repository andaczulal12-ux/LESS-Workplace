from backend.permissions import check_permission

from backend.assistant_intent import (
    recognize_intent,
    validate_intent
)

from backend.assistant_employees import (
    find_employees
)

from backend.assistant_documents import (
    find_documents
)

from backend.assistant_time import (
    get_working_hours
)

from backend.assistant_earnings import (
    get_personal_earnings
)

from backend.assistant_navigation import (
    get_navigation
)

from backend.assistant_responses import (
    generate_response
)


def ask_assistant(
    current_user: dict,
    message: str
) -> dict:

    check_permission(
        current_user,
        "use_ai_assistant"
    )

    intent = validate_intent(
        recognize_intent(message)
    )

    if intent.intent == "find_employee":

        result = find_employees(
            current_user=current_user,
            search_query=intent.search_query
        )

    elif intent.intent == "find_document":

        result = find_documents(
            current_user=current_user,
            search_query=intent.search_query
        )

    elif intent.intent == "get_working_hours":

        result = get_working_hours(
            current_user=current_user,
            period=intent.period,
            year=intent.year,
            month=intent.month
        )

    elif intent.intent == "get_earnings":

        result = get_personal_earnings(
            current_user=current_user,
            period=intent.period,
            year=intent.year,
            month=intent.month
        )

    elif intent.intent == "navigate":

        result = get_navigation(
            current_user=current_user,
            target=intent.target
        )

    elif intent.intent == "general_help":

        result = {
            "type": "help"
        }

    else:

        result = {
            "type": "unsupported"
        }

    response_message = generate_response(
        intent,
        result
    )

    return {
        "assistant": "Lessie",
        "intent": intent.intent,
        "message": response_message,
        "result": result
    }