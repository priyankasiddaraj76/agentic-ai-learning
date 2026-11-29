from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from src.config import GEMINI_API_KEY, LLM_MODEL

client = genai.Client(api_key=GEMINI_API_KEY)

class AnswerEvaluation(BaseModel):
    faithfulness_score: int = Field(ge=1, le=5)
    relevance_score: int = Field(ge=1, le=5)
    explanation: str

def evaluate_answer(question: str, answer: str, retrieved_context: str) -> dict:
    prompt = f"""
    You are evaluating a Retrieval-Augmented Generation system.

    Evaluate the answer using the supplied question and retrieved context.

    FAITHFULNESS:
    Does every factual claim in the answer have support in the context?

    RELEVANCE:
    Does the answer directly address the question?

    Give both scores from 1 to 5.

    Do not reward an answer for containing information that is
    not supported by the context.

    Question:
    {question}

    Retrieved context:
    {retrieved_context}

    Generated answer:
    {answer}
    """

    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=AnswerEvaluation
        )
    )

    evaluation = AnswerEvaluation.model_validate_json(response.text)

    return evaluation.model_dump()