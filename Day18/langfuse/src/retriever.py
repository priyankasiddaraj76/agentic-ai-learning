import psycopg

from pgvector import Vector
from pgvector.psycopg import register_vector

from src.config import (DATABASE_URL, VECTOR_CANDIDATES)
from src.embeddings import generate_embedding

def vector_search(question: str) -> list[dict]:

    # Generate question embedding
    query_embedding = Vector(
        generate_embedding(question, task_type="RETRIEVAL_QUERY")
    )

    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    c.id,
                    c.document_id,
                    c.content,
                    c.page_number,
                    COALESCE(d.title, c.source, 'Unknown document') AS title,
                    d.source_url,
                    1 - (c.embedding <=> %s) AS similarity
                FROM document_chunks c
                LEFT JOIN documents d ON d.id = c.document_id
                WHERE c.embedding IS NOT NULL
                ORDER BY c.embedding <=> %s
                LIMIT %s
                """,
                (
                    query_embedding,
                    query_embedding,
                    VECTOR_CANDIDATES
                )
            )

            rows = cur.fetchall()

    results = []
    for rank, row in enumerate(rows, start=1):
        results.append({
            "chunk_id": row[0],
            "document_id": row[1],
            "content": row[2],
            "page_number": row[3],
            "title": row[4],
            "source_url": row[5],
            "similarity": float(row[6]),
            "rank": rank
        })

    return results
