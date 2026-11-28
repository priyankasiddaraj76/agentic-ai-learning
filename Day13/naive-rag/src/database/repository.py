import os
from uuid import uuid4
from datetime import date

import psycopg
from psycopg.rows import dict_row
from pgvector import Vector
from pgvector.psycopg import register_vector

from dotenv import load_dotenv

load_dotenv()

class Repository:

    def __init__(self):
        self.database_url = os.getenv("DATABASE_URL")

        if not self.database_url:
            raise ValueError("DATABASE_URL is missing")

    def _get_connection(self):
        """
        Open a PostgreSQL connection and register pgvector.
        """

        conn = psycopg.connect(self.database_url, row_factory=dict_row)
        register_vector(conn)

        return conn

    @staticmethod
    def _parse_date(value):
        """
        Convert ISO date strings to Python date objects.
        """
        if not value:
            return None

        if isinstance(value, date):
            return value

        return date.fromisoformat(value)

    def get_document_by_source_key(self, source_key: str) -> dict | None:
        """
        Find an existing document using its stable source key.
        """
        with self._get_connection() as conn:
            result = conn.execute(
                """
                SELECT *
                FROM documents
                WHERE source_key= %s
                """,
                (source_key,)
            ).fetchone()

            return result

    def insert_document_and_chunks(self, source_key: str, metadata: dict, chunks: list[dict]):
        """
        Insert a new document and its chunks atomically.
        """
        document_id = uuid4()

        with self._get_connection() as conn:
            # The connection context commits on success
            # and rolls back if an exception occurs.

            conn.execute(
                """
                INSERT INTO documents (
                    id,
                    source_key,
                    title,
                    source_url,
                    publisher,
                    document_type,
                    publication_date,
                    effective_date,
                    updated_date,
                    version_hash,
                    status
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, 'active'
                )
                """,
                (
                    document_id,
                    source_key,
                    metadata["title"],
                    metadata.get("source_url"),
                    metadata.get("publisher"),
                    metadata.get("document_type"),
                    self._parse_date(
                        metadata.get("publication_date")
                    ),
                    self._parse_date(
                        metadata.get("effective_date")
                    ),
                    self._parse_date(
                        metadata.get("updated_date")
                    ),
                    metadata["version_hash"]
                )
            )

            self._insert_chunks(conn, document_id, chunks)

        return document_id

    def replace_document_and_chunks(self, document_id, metadata: dict, chunks: list[dict]):
        """
        Update an existing document and replace its chunks.

        Both operations happen in one transaction.
        """
        with self._get_connection() as conn:
            conn.execute(
                """
                UPDATE documents
                SET
                    title = %s,
                    source_url = %s,
                    publisher = %s,
                    document_type = %s,
                    publication_date = %s,
                    effective_date = %s,
                    updated_date = %s,
                    version_hash = %s,
                    status = 'active',
                    ingested_at = NOW()
                WHERE id = %s
                """,
                (
                    metadata["title"],
                    metadata.get("source_url"),
                    metadata.get("publisher"),
                    metadata.get("document_type"),
                    self._parse_date(
                        metadata.get("publication_date")
                    ),
                    self._parse_date(
                        metadata.get("effective_date")
                    ),
                    self._parse_date(
                        metadata.get("updated_date")
                    ),
                    metadata["version_hash"],
                    document_id
                )
            )

            # Remove old chunks.
            conn.execute(
                """
                DELETE FROM document_chunks
                WHERE document_id = %s
                """,
                (document_id,)
            )

            # Insert updated chunks.
            self._insert_chunks(
                conn,
                document_id,
                chunks
            )

        return document_id

    def _insert_chunks(self, conn, document_id, chunks: list[dict]):
        """
        Insert all chunks and their embeddings.
        """

        rows = []

        for chunk in chunks:
            rows.append((
                document_id,
                chunk["content"],
                Vector(chunk["embedding"]),
                chunk["page_number"],
                chunk["chunk_index"],
                chunk["content_hash"]
            ))

        conn.executemany(
            """
            INSERT INTO document_chunks (
                document_id,
                content,
                embedding,
                page_number,
                chunk_index,
                content_hash
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            rows
        )

# Create one reusable repository instance.
repository = Repository()