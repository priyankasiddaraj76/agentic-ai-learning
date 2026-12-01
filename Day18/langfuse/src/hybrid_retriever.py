import psycopg

from src.config import (DATABASE_URL, FULLTEXT_CANDIDATES, FINAL_TOP_K)
from src.retriever import vector_search
from src.rrf import reciprocal_rank_fusion

def fulltext_search(question: str) -> list[dict]:
    with psycopg.connect(DATABASE_URL) as conn:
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
                    ts_rank_cd(
                        c.search_vector,
                        websearch_to_tsquery('english', %s)
                    ) AS relevance
                FROM document_chunks c
                LEFT JOIN documents d ON d.id = c.document_id
                WHERE c.search_vector @@ websearch_to_tsquery('english', %s)
                ORDER BY relevance DESC
                LIMIT %s
                """,
                (question, question, FULLTEXT_CANDIDATES)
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
            "relevance": float(row[6]),
            "rank": rank
        })

    return results

def hybrid_search(question: str) -> list[dict]:
    # Search 1: Semantic Vector Search
    vector_results = vector_search(question)

    # Search 2: Keyword full-text search
    fulltext_results = fulltext_search(question)

    # Merge using Reciprocal Rank Fusion (RRF)
    hybrid_results = reciprocal_rank_fusion(
        vector_results,
        fulltext_results,
        top_k=FINAL_TOP_K,
    )

    return hybrid_results