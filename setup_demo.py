import os
from dotenv import load_dotenv

load_dotenv(".env")

from backend.database import init_database
from backend.session_migration import migrate_token_version
from backend.organization import init_organization
from backend.presence import init_presence
from backend.messages import init_messages
from backend.attachments import init_attachments
from backend.time_tracking import init_time_tracking
from backend.documents import init_documents
from backend.document_categories import seed_document_categories
from backend.inbox import init_inbox
from backend.ai_overrides import init_ai_overrides

from backend.seed import seed_database
from backend.seed_wages import seed_wages
from backend.seed_documents import seed_documents
from backend.seed_inbox import seed_inbox


def setup_demo():
    password = os.getenv("DEMO_USER_PASSWORD", "")

    if len(password) < 12:
        raise ValueError(
            "Set DEMO_USER_PASSWORD with at least 12 characters."
        )

    print("Initializing LESS Workplace...")

    init_database()
    migrate_token_version()
    init_organization()
    init_presence()
    init_messages()
    init_attachments()
    init_time_tracking()
    init_documents()
    seed_document_categories()
    init_inbox()
    init_ai_overrides()

    print("Creating demonstration employees...")
    seed_database()

    print("Configuring hourly wages...")
    seed_wages()

    print("Creating demonstration documents...")
    seed_documents()

    print("Creating demonstration emails...")
    seed_inbox()

    print()
    print("LESS demonstration setup completed.")


if __name__ == "__main__":
    setup_demo()
