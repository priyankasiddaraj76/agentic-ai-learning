from pydantic import BaseModel
from google import genai
from google.genai import types

from src.config import GEMINI_API_KEY, LLM_MODEL


client = genai.Client(api_key=GEMINI_API_KEY)


class EvidenceCheck(BaseModel):
    sufficient: bool
    explanation: str

def check_evidence(question: str, retrieved_context: str) -> EvidenceCheck:
    if not retrieved_context.strip():
        return EvidenceCheck(sufficient=False, explanation="No context was retrieved.")

    prompt = f"""
    You are checking whether retrieved computational-biology documents
    contain sufficient evidence to answer a user's question.

    Use ONLY the supplied context.

    Return sufficient=true only if the context explicitly
    supports an accurate answer to the question.

    Return sufficient=false if:
    - The requested information is absent.
    - The context discusses only a related topic.
    - Answering requires guessing or outside knowledge.
    - Important details required by the question are missing.

    Do not assume that a statement is true just because it
    sounds plausible.

    Question:
    {question}

    Retrieved context:
    {retrieved_context}
    """

    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=EvidenceCheck
        )
    )

    return EvidenceCheck.model_validate_json(response.text)
