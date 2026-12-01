from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from src.config import LLM_MODEL, GEMINI_API_KEY
from evaluation.judge_rubrics import FAITHFULNESS_RUBRIC, CORRECTNESS_RUBRIC

client = genai.Client(api_key=GEMINI_API_KEY)

class JudgeEvaluation(BaseModel):
    faithfulness_score: int = Field(ge=1, le=5)
    correctness_score: int = Field(ge=1, le=5)
    faithfulness_reason: str
    correctness_reason: str
    unsupported_claims: list[str]
    identified_errors: list[str]

def evaluate_with_llm_judge(question: str, answer: str, retrieved_context: str, reference_answer: str, question_type: str="answerable") -> dict:
    prompt = f"""
    You are an independent evaluator of a
    computational biology-document RAG system.

    Evaluate the generated answer using the two rubrics below.

    FAITHFULNESS RUBRIC:
    {FAITHFULNESS_RUBRIC}

    CORRECTNESS RUBRIC:
    {CORRECTNESS_RUBRIC}

    IMPORTANT:
    - Evaluate faithfulness using retrieved context only.
    - Evaluate correctness using the verified reference answer.
    - Do not confuse the two dimensions.
    - Accept semantically equivalent wording.
    - Identify unsupported claims and factual errors.
    - Do not invent errors.
    - The question type is {question_type}.
    - If the question is unanswerable, evaluate whether
    the generated answer appropriately abstains.
    - If reference_answer is null, do not invent one.
    For an unanswerable question, judge whether abstention
    is the correct behavior based on the supplied evidence.

    QUESTION:
    {question}

    RETRIEVED CONTEXT:
    {retrieved_context}

    REFERENCE ANSWER:
    {reference_answer if reference_answer is not None else "No reference answer: this question is unanswerable."}

    GENERATED ANSWER:
    {answer}
    """

    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=JudgeEvaluation,
            temperature=0)
    )

    evaluation = JudgeEvaluation.model_validate_json(response.text)
    return evaluation.model_dump()