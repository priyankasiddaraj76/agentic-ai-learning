import argparse
import json

import psycopg
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from src.config import DATABASE_URL, GEMINI_API_KEY, LLM_MODEL

client = genai.Client(api_key=GEMINI_API_KEY)

class CandidateQuestion(BaseModel):
    question: str
    draft_answer: str
    relevant_chunk_ids: list[str]
    source: str
    page_numbers: list[int]
    question_type: str = "answerable"

class CandidateQuestionList(BaseModel):
    questions: list[CandidateQuestion]

def generate_questions(chunks: list[dict]) -> list[dict]:
    document_context = ""

    for chunk in chunks:
        document_context += f"""
        Chunk ID: {chunk['id']}
        Source: {chunk.get('source', 'Unknown')}
        Page: {chunk.get('page_number', 'Unknown')}

        Content:
        {chunk['content']}

        -----------------------
        """

    prompt = f"""
    You are helping create an evaluation dataset for a
    computational biology-related document Retrieval-Augmented Generation system.

    Generate 10 diverse candidate questions based ONLY on
    the supplied document chunks.

    Requirements:

    1. Questions must be answerable using the supplied chunks.
    2. Generate a mixture of factual, conceptual and
       multi-part questions.
    3. Avoid duplicate or overly similar questions.
    4. Provide a concise draft answer.
    5. Include the exact chunk IDs that support the answer.
    6. Include the source and page numbers.
    7. Do not invent facts, chunk IDs or page numbers.
    8. If the evidence is insufficient, do not generate
       a question from that evidence.

    Document chunks:

    {document_context}
    """

    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=CandidateQuestionList
        )
    )

    result = CandidateQuestionList.model_validate_json(response.text)
    return [ question.model_dump() for question in result.questions ]


def load_chunks(limit: int = 30, source: str | None = None) -> list[dict]:
    if limit < 1:
        raise ValueError("limit must be greater than zero")

    query = """
        SELECT id, source, page_number, content
        FROM document_chunks
        WHERE content IS NOT NULL AND BTRIM(content) <> ''
    """
    params = []

    if source:
        query += " AND source = %s"
        params.append(source)

    query += " ORDER BY source, page_number, id LIMIT %s"
    params.append(limit)

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(query, tuple(params))
            rows = cur.fetchall()

    return [
        {
            "id": str(row[0]),
            "source": row[1] or "Unknown",
            "page_number": row[2],
            "content": row[3],
        }
        for row in rows
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate candidate evaluation questions from stored chunks."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=30,
        help="Maximum number of chunks to send to Gemini (default: 30).",
    )
    parser.add_argument(
        "--source",
        help="Only use chunks whose source exactly matches this value.",
    )
    args = parser.parse_args()

    chunks = load_chunks(limit=args.limit, source=args.source)
    if not chunks:
        raise RuntimeError("No document chunks matched the requested source.")

    candidates = generate_questions(chunks)
    with open("evaluation/candidate_questions.json", "w", encoding="utf-8") as file:
        json.dump(candidates, file, indent=4, ensure_ascii=False)

    print(f"Generated {len(candidates)} candidate questions.")
    print("Saved to evaluation/candidate_questions.json.")


if __name__ == "__main__":
    main()