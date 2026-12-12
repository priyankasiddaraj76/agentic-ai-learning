
# src/db.py

import os

from contextlib import contextmanager

import psycopg

from dotenv import load_dotenv
from pgvector.psycopg import register_vector


load_dotenv()


DATABASE_URL = os.getenv("DATABASE_URL")


if not DATABASE_URL:
    raise ValueError(
        "DATABASE_URL is missing from the .env file."
    )


@contextmanager
def get_db_connection():
    """
    Create and manage a PostgreSQL connection.

    - Opens a database connection.
    - Registers pgvector support.
    - Commits successful transactions.
    - Rolls back failed transactions.
    - Closes the connection.
    """

    connection = None

    try:
        connection = psycopg.connect(
            DATABASE_URL
        )

        # Enable pgvector type adaptation.
        register_vector(connection)

        yield connection

        connection.commit()

    except Exception:
        if connection is not None:
            connection.rollback()

        raise

    finally:
        if connection is not None:
            connection.close()


def test_db_connection():
    """
    Verify PostgreSQL connectivity.
    """

    with get_db_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                "SELECT current_database(), current_user;"
            )

            result = cursor.fetchone()

            print("Database connection successful!")
            print("Database:", result[0])
            print("User:", result[1])


if __name__ == "__main__":
    test_db_connection()
