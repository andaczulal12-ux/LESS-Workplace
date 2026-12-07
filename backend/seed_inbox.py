from backend.database import (
    get_connection,
    init_database
)

from backend.inbox import init_inbox


DEMO_EMAILS = [

    (
        "Daniel Brooks",
        "daniel@customer.example",
        "System unavailable",
        "Our entire team has been unable to access "
        "the platform since this morning. We have "
        "an important deadline today and need "
        "immediate technical assistance.",
        "IT"
    ),

    (
        "Emma Wilson",
        "emma@customer.example",
        "Password reset request",
        "I forgot my password and cannot access "
        "my account. Could you please help me "
        "restore access?",
        "IT"
    ),

    (
        "Oliver Martin",
        "oliver@customer.example",
        "Software integration question",
        "We would like to integrate your platform "
        "with our existing accounting software. "
        "Could you provide technical documentation?",
        "IT"
    ),

    (
        "Mia Fischer",
        "mia@customer.example",
        "Potential security incident",
        "We noticed several unexpected login "
        "attempts on our company account. "
        "Please investigate this immediately.",
        "IT"
    ),

    (
        "Noah Anderson",
        "noah@customer.example",
        "Request for product demonstration",
        "Our company is interested in your services. "
        "We would like to schedule a product "
        "demonstration next week.",
        "Sales"
    ),

    (
        "Isabella Romano",
        "isabella@customer.example",
        "Enterprise pricing inquiry",
        "We are looking for a solution for "
        "approximately 150 employees. Could you "
        "send us information about enterprise pricing?",
        "Sales"
    ),

    (
        "James Taylor",
        "james@customer.example",
        "Incorrect invoice amount",
        "The invoice we received contains an "
        "unexpected additional charge of 850 EUR. "
        "Please review the invoice before our "
        "payment deadline tomorrow.",
        "Sales"
    ),

    (
        "Amelia Schmidt",
        "amelia@customer.example",
        "Contract renewal",
        "Our current subscription expires next month. "
        "We would like to discuss renewal options "
        "and available discounts.",
        "Sales"
    ),

    (
        "Lucas Bernard",
        "lucas@customer.example",
        "Software developer application",
        "I am interested in the software developer "
        "position advertised by your company. "
        "Could you provide information about "
        "the application process?",
        "Human Resources"
    ),

    (
        "Charlotte Davis",
        "charlotte@customer.example",
        "Internship opportunity",
        "I am currently studying computer science "
        "and looking for a summer internship. "
        "Does your company offer internship positions?",
        "Human Resources"
    ),

    (
        "Ethan Müller",
        "ethan@customer.example",
        "Interview confirmation",
        "Thank you for inviting me to an interview. "
        "I would like to confirm my availability "
        "for the proposed appointment.",
        "Human Resources"
    ),

    (
        "Sophia Garcia",
        "sophia@customer.example",
        "Recruitment partnership",
        "Our recruitment agency specializes in "
        "technology professionals. We would like "
        "to discuss a potential partnership.",
        "Human Resources"
    ),

    (
        "William Chen",
        "william@customer.example",
        "Strategic business partnership",
        "We are interested in establishing a "
        "long-term strategic partnership with "
        "your company. Could we arrange a meeting "
        "with your executive team?",
        "Management"
    ),

    (
        "Ava Johnson",
        "ava@customer.example",
        "Formal customer complaint",
        "We have contacted your support team "
        "several times without receiving a solution. "
        "We are considering terminating our contract "
        "unless this issue is resolved immediately.",
        "Management"
    ),

    (
        "Benjamin Lee",
        "benjamin@customer.example",
        "General company inquiry",
        "I recently discovered your company and "
        "would like to learn more about your "
        "products and services.",
        None
    ),

    (
        "Harper Brown",
        "harper@customer.example",
        "Account access and billing issue",
        "We cannot access our account and have "
        "also received an incorrect invoice. "
        "Please direct this request to the "
        "appropriate team.",
        None
    ),

    (
        "Henry Walker",
        "henry@customer.example",
        "Urgent service interruption",
        "Our business operations have stopped "
        "because your service is unavailable. "
        "We are losing revenue every hour. "
        "Please respond as soon as possible.",
        None
    ),

    (
        "Evelyn Moore",
        "evelyn@customer.example",
        "Thank you for your assistance",
        "I wanted to thank your team for the "
        "excellent support we received last week. "
        "Everything is working perfectly now.",
        None
    )

]


def seed_inbox():

    init_database()

    init_inbox()

    connection = get_connection()

    created_count = 0

    try:

        connection.execute("BEGIN IMMEDIATE")

        departments = {

            row["name"]: row["id"]

            for row in connection.execute(
                """
                SELECT id, name
                FROM departments
                """
            ).fetchall()

        }

        for email in DEMO_EMAILS:

            (
                sender_name,
                sender_email,
                subject,
                body,
                department
            ) = email

            department_id = None

            if department is not None:

                if department not in departments:

                    raise ValueError(
                        f"Department not found: {department}"
                    )

                department_id = departments[department]

            existing_email = connection.execute(
                """
                SELECT id

                FROM customer_emails

                WHERE sender_email = ?

                AND subject = ?
                """,
                (
                    sender_email,
                    subject
                )
            ).fetchone()

            if existing_email is not None:

                continue

            connection.execute(
                """
                INSERT INTO customer_emails (

                    sender_name,
                    sender_email,
                    subject,
                    body,
                    department_id

                )

                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    sender_name,
                    sender_email,
                    subject,
                    body,
                    department_id
                )
            )

            created_count += 1

        connection.commit()

        print(
            f"Demo customer emails created: "
            f"{created_count}"
        )

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


if __name__ == "__main__":

    seed_inbox()