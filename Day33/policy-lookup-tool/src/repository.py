
# src/repository.py

from typing import Any
from uuid import UUID

from psycopg.rows import dict_row

from src.db import get_db_connection


def _vector_to_string(vector: list[float]) -> str:
    return "[" + ",".join(str(float(value)) for value in vector) + "]"


class Repository:
    """
    Handles database operations for the RAG application.
    """

    # --------------------------------------------------
    # 1. Vector Search
    # --------------------------------------------------

    def vector_search(
        self,
        query_embedding: list[float],
        top_k: int = 20,
    ) -> list[dict]:
        """
        Retrieve chunks based on vector similarity.

        Uses cosine distance:
            embedding <=> query_embedding
        """

        query_vector = _vector_to_string(query_embedding)

        sql = """
            SELECT
                dc.id AS chunk_id,
                dc.document_id,
                dc.content,
                dc.page_number,
                dc.chunk_index,
                d.source_key AS source,
                d.title AS document_title,
                1 - (dc.embedding <=> %s::vector) AS score

            FROM document_chunks dc

            JOIN documents d
                ON dc.document_id = d.id

            WHERE dc.embedding IS NOT NULL

            ORDER BY dc.embedding <=> %s::vector

            LIMIT %s;
        """

        with get_db_connection() as connection:

            with connection.cursor(
                row_factory=dict_row
            ) as cursor:

                cursor.execute(
                    sql,
                    (
                        query_vector,
                        query_vector,
                        top_k,
                    ),
                )

                return cursor.fetchall()

    # --------------------------------------------------
    # 2. Full-Text Search
    # --------------------------------------------------

    def fulltext_search(
        self,
        query: str,
        top_k: int = 20,
    ) -> list[dict]:
        """
        Retrieve chunks using PostgreSQL full-text search.

        Uses:
            websearch_to_tsquery()
            ts_rank_cd()
        """

        sql = """
            SELECT
                dc.id AS chunk_id,
                dc.document_id,
                dc.content,
                dc.page_number,
                dc.chunk_index,
                d.source_key AS source,
                d.title AS document_title,

                ts_rank_cd(
                    dc.search_vector,
                    websearch_to_tsquery('english', %s)
                ) AS score

            FROM document_chunks dc

            JOIN documents d
                ON dc.document_id = d.id

            WHERE dc.search_vector @@
                websearch_to_tsquery('english', %s)

            ORDER BY score DESC

            LIMIT %s;
        """

        with get_db_connection() as connection:

            with connection.cursor(
                row_factory=dict_row
            ) as cursor:

                cursor.execute(
                    sql,
                    (
                        query,
                        query,
                        top_k,
                    ),
                )

                return cursor.fetchall()

    # --------------------------------------------------
    # 3. Find Document
    # --------------------------------------------------

    def get_document_by_source_key(
        self,
        source_key: str,
    ) -> dict | None:
        """
        Find a document using its unique source key.
        """

        sql = """
            SELECT *
            FROM documents
            WHERE source_key = %s;
        """

        with get_db_connection() as connection:

            with connection.cursor(
                row_factory=dict_row
            ) as cursor:

                cursor.execute(
                    sql,
                    (source_key,),
                )

                return cursor.fetchone()

    # --------------------------------------------------
    # 4. Insert Document and Chunks
    # --------------------------------------------------

    def insert_document_and_chunks(
        self,
        source_key: str,
        title: str,
        chunks: list[dict],
    ) -> UUID:
        """
        Insert a document and all its chunks
        in one transaction.

        Each chunk must contain:
            content
            embedding
            page_number
            chunk_index
            content_hash
        """

        document_sql = """
            INSERT INTO documents (
                source_key,
                title
            )
            VALUES (%s, %s)

            RETURNING id;
        """

        with get_db_connection() as connection:

            with connection.cursor() as cursor:

                cursor.execute(
                    document_sql,
                    (
                        source_key,
                        title,
                    ),
                )

                document_id = cursor.fetchone()[0]

                self._insert_chunks(
                    cursor,
                    document_id,
                    chunks,
                )

                return document_id

    # --------------------------------------------------
    # 5. Replace Existing Document Chunks
    # --------------------------------------------------

    def replace_document_and_chunks(
        self,
        document_id: UUID,
        chunks: list[dict],
    ):
        """
        Replace all chunks belonging to a document.
        """

        delete_sql = """
            DELETE FROM document_chunks
            WHERE document_id = %s;
        """

        with get_db_connection() as connection:

            with connection.cursor() as cursor:

                cursor.execute(
                    delete_sql,
                    (document_id,),
                )

                self._insert_chunks(
                    cursor,
                    document_id,
                    chunks,
                )

    # --------------------------------------------------
    # 6. Internal Chunk Insertion
    # --------------------------------------------------

    @staticmethod
    def _insert_chunks(
        cursor: Any,
        document_id: UUID,
        chunks: list[dict],
    ):
        """
        Insert chunks for a document.
        """

        sql = """
            INSERT INTO document_chunks (
                document_id,
                content,
                embedding,
                page_number,
                chunk_index,
                content_hash
            )
            VALUES (
                %s, %s, %s::vector, %s, %s, %s
            );
        """

        for chunk in chunks:

            cursor.execute(
                sql,
                (
                    document_id,
                    chunk["content"],
                    _vector_to_string(chunk["embedding"]),
                    chunk.get("page_number"),
                    chunk["chunk_index"],
                    chunk["content_hash"],
                ),
            )


# ------------------------------------------------------
# Singleton Repository Instance
# ------------------------------------------------------

repository = Repository()
