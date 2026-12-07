from backend.database import get_connection


def init_inbox():

    connection = get_connection()

    try:

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS customer_emails (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                sender_name TEXT NOT NULL,

                sender_email TEXT NOT NULL,

                subject TEXT NOT NULL
                    CHECK (
                        length(trim(subject))
                        BETWEEN 1 AND 300
                    ),

                body TEXT NOT NULL
                    CHECK (
                        length(trim(body))
                        BETWEEN 1 AND 20000
                    ),

                department_id INTEGER,

                priority TEXT NOT NULL
                    DEFAULT 'unclassified'
                    CHECK (
                        priority IN (
                            'unclassified',
                            'low',
                            'normal',
                            'high',
                            'urgent'
                        )
                    ),

                status TEXT NOT NULL
                    DEFAULT 'open'
                    CHECK (
                        status IN (
                            'open',
                            'in_progress',
                            'resolved'
                        )
                    ),

                ai_summary TEXT,

                ai_processed_at TEXT,

                received_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (department_id)
                    REFERENCES departments(id)
            );


            CREATE TABLE IF NOT EXISTS email_read_status (

                email_id INTEGER NOT NULL,

                user_id INTEGER NOT NULL,

                read_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY (email_id, user_id),

                FOREIGN KEY (email_id)
                    REFERENCES customer_emails(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            );


            CREATE INDEX IF NOT EXISTS
                idx_inbox_department

            ON customer_emails(department_id);


            CREATE INDEX IF NOT EXISTS
                idx_inbox_priority

            ON customer_emails(priority);


            CREATE INDEX IF NOT EXISTS
                idx_inbox_status

            ON customer_emails(status);


            CREATE INDEX IF NOT EXISTS
                idx_inbox_received

            ON customer_emails(received_at DESC);


            CREATE INDEX IF NOT EXISTS
                idx_email_read_user

            ON email_read_status(user_id);
            """
        )

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()