def get_period_label(intent):

    if intent.period == "today":
        return "today"

    if intent.period == "this_month":
        return "this month"

    if intent.period == "specific_month":
        return f"{intent.month:02d}/{intent.year}"

    return ""


def generate_response(
    intent,
    result: dict
) -> str:

    if intent.intent == "find_employee":

        count = result["total_count"]

        if count == 0:
            return (
                "I couldn't find an employee "
                "matching your request."
            )

        if count == 1:

            employee = result["employees"][0]

            return (
                f"I found {employee['full_name']}, "
                f"who works as "
                f"{employee['position']} "
                f"in the {employee['department']} "
                f"department."
            )

        return (
            f"I found {count} employees "
            f"matching your request."
        )

    if intent.intent == "find_document":

        count = result["total_count"]

        if count == 0:
            return (
                "I couldn't find an accessible "
                "document matching your request."
            )

        if count == 1:

            document = result["documents"][0]

            return (
                f"I found your requested document: "
                f"{document['title']}. "
                f"You can download it below."
            )

        return (
            f"I found {count} accessible documents "
            f"matching your request."
        )

    if intent.intent == "get_working_hours":

        data = result["data"]
        period = get_period_label(intent)

        return (
            f"Your net working time for {period} "
            f"is {data['working_duration']}. "
            f"Your total break time is "
            f"{data['break_duration']}."
        )

    if intent.intent == "get_earnings":

        data = result["data"]
        period = get_period_label(intent)

        return (
            f"Your estimated gross earnings "
            f"for {period} are "
            f"{data['gross_earnings']} EUR. "
            f"This amount is before taxes "
            f"and deductions."
        )

    if intent.intent == "navigate":

        page_name = result["page_name"]

        return (
            f"Let me show you where to find "
            f"{page_name}!"
        )

    if intent.intent == "general_help":

        return (
            "Hi! I'm Lessie, your personal "
            "workplace assistant. "
            "I can help you find employees, "
            "retrieve accessible documents, "
            "check your working hours, "
            "calculate your estimated earnings "
            "and navigate LESS Workplace."
        )

    return (
        "I can't perform that request. "
        "I can help you with employees, "
        "documents, working hours, earnings "
        "and workplace navigation."
    )