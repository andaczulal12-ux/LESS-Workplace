from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

from starlette.datastructures import UploadFile

from backend.database import get_connection, init_database

from backend.documents import init_documents

from backend.document_categories import (
    seed_document_categories
)

from backend.document_upload import create_document


PERSONAL_DOCUMENTS = [

    (
        "Employment Contract 2026",
        "Employment Contracts",
        "employment_contract"
    ),

    (
        "November Payslip 2026",
        "Payslips",
        "november_payslip"
    ),

    (
        "Professional Training Certificate",
        "Certificates",
        "training_certificate"
    )
]


COMPANY_DOCUMENTS = [

    (
        "Employee Handbook 2026",
        "Employee Handbook",
        "employee_handbook"
    ),

    (
        "Remote Work Policy",
        "Company Policies",
        "remote_work_policy"
    ),

    (
        "Vacation Request Form",
        "Internal Forms",
        "vacation_request"
    ),

    (
        "IT Security Training Guide",
        "Training Materials",
        "security_training"
    ),

    (
        "Company Update December 2026",
        "Company Announcements",
        "company_update"
    )
]


def generate_pdf(
    title: str,
    employee_name: str,
    category: str
):

    buffer = BytesIO()

    pdf = canvas.Canvas(
        buffer,
        pagesize=A4
    )

    width, height = A4

    pdf.setTitle(title)

    pdf.setAuthor("LESS Workplace")

    pdf.setFillColor(
        HexColor("#291D19")
    )

    pdf.rect(
        0,
        height - 130,
        width,
        130,
        fill=1,
        stroke=0
    )

    pdf.setFillColor(
        HexColor("#FFFFFF")
    )

    pdf.setFont(
        "Helvetica-Bold",
        32
    )

    pdf.drawString(
        45,
        height - 60,
        "LESS"
    )

    pdf.setFont(
        "Helvetica",
        12
    )

    pdf.drawString(
        45,
        height - 85,
        "Less work. More impact."
    )

    pdf.setFillColor(
        HexColor("#291D19")
    )

    pdf.setFont(
        "Helvetica-Bold",
        19
    )

    pdf.drawString(
        45,
        height - 185,
        title
    )

    pdf.setFont(
        "Helvetica",
        11
    )

    lines = [

        f"Employee / Audience: {employee_name}",

        f"Category: {category}",

        "Company: LESS Workplace Demo",

        "Document year: 2026",

        "",

        "This document was automatically generated",

        "for the LESS Workplace demonstration.",

        "",

        "All information is fictional.",

        "This document has no legal validity."
    ]

    y = height - 230

    for line in lines:

        pdf.drawString(
            45,
            y,
            line
        )

        y -= 23

    pdf.setStrokeColor(
        HexColor("#D8C6AE")
    )

    pdf.line(
        45,
        75,
        width - 45,
        75
    )

    pdf.setFont(
        "Helvetica",
        9
    )

    pdf.drawString(
        45,
        55,
        "LESS Workplace | DEMO DOCUMENT"
    )

    pdf.showPage()

    pdf.save()

    buffer.seek(0)

    return buffer


def document_exists(
    title,
    scope,
    owner_id
):

    connection = get_connection()

    try:

        result = connection.execute(
            """
            SELECT id
            FROM documents

            WHERE title = ?
            AND scope = ?
            AND owner_id IS ?
            """,
            (
                title,
                scope,
                owner_id
            )
        ).fetchone()

        return result is not None

    finally:

        connection.close()


def find_category_id(name, scope):

    connection = get_connection()

    try:

        category = connection.execute(
            """
            SELECT id
            FROM document_categories

            WHERE name = ?
            AND scope = ?
            """,
            (
                name,
                scope
            )
        ).fetchone()

        if category is None:

            raise LookupError(
                "Document category not found."
            )

        return category["id"]

    finally:

        connection.close()


def create_demo_document(
    uploader_id,
    title,
    category,
    filename,
    scope,
    owner_id,
    employee_name
):

    if document_exists(
        title,
        scope,
        owner_id
    ):

        return False

    category_id = find_category_id(
        category,
        scope
    )

    pdf_buffer = generate_pdf(
        title,
        employee_name,
        category
    )

    file = UploadFile(
        file=pdf_buffer,
        filename=f"{filename}.pdf"
    )

    try:

        create_document(

            uploaded_by=uploader_id,

            title=title,

            description=(
                f"Fictional demo document: {category}"
            ),

            category_id=category_id,

            scope=scope,

            owner_id=owner_id,

            file=file
        )

        return True

    finally:

        pdf_buffer.close()


def seed_documents():

    init_database()

    init_documents()

    seed_document_categories()

    connection = get_connection()

    try:

        hr_manager = connection.execute(
            """
            SELECT id
            FROM users

            WHERE email = ?
            """,
            ("priya@less.example",)
        ).fetchone()

        if hr_manager is None:

            raise LookupError(
                "Run backend.seed before seeding documents."
            )

        uploader_id = hr_manager["id"]

        employees = connection.execute(
            """
            SELECT id, full_name
            FROM users

            WHERE email IN (
                'alexander@less.example',
                'zeynep@less.example',
                'priya@less.example',
                'omar@less.example',
                'minjun@less.example',
                'aiko@less.example',
                'sofia@less.example',
                'lucas@less.example'
            )

            ORDER BY id
            """
        ).fetchall()

    finally:

        connection.close()

    created_count = 0

    for employee in employees:

        for title, category, filename in PERSONAL_DOCUMENTS:

            created = create_demo_document(

                uploader_id=uploader_id,

                title=title,

                category=category,

                filename=filename,

                scope="personal",

                owner_id=employee["id"],

                employee_name=employee["full_name"]
            )

            if created:

                created_count += 1

    for title, category, filename in COMPANY_DOCUMENTS:

        created = create_demo_document(

            uploader_id=uploader_id,

            title=title,

            category=category,

            filename=filename,

            scope="company",

            owner_id=None,

            employee_name="All employees"
        )

        if created:

            created_count += 1

    print(
        f"Demo documents created: {created_count}"
    )


if __name__ == "__main__":

    seed_documents()