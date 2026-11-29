from google import genai
from src.config import GEMINI_API_KEY, LLM_MODEL

client = genai.Client(api_key=GEMINI_API_KEY)

def rewrite_followup(question: str, history: list[dict]) -> str:
    # No conversation context: nothing to rewrite.
    if not history:
        return question

    conversation = "\n".join(
        f"{message['role']}: {message['content']}"
        for message in history
    )

    prompt = f"""
    You are a query rewriting assistant for a regulatory document RAG system.

    Your task is to rewrite the user's latest question into a
    standalone question that can be understood without conversation history.

    Rules:
    1. Preserve the user's original intent.
    2. Resolve pronouns and references using conversation history.
    3. Retain relevant regulatory names, document names, and article numbers.
    4. Do not answer the question.
    5. Do not introduce assumptions or unrelated topics.
    6. If the question is already standalone, return it unchanged.
    7. Return only the rewritten question.

    Conversation history:
    {conversation}

    Latest user question:
    {question}

    Standalone question:
    """

    response = client.models.generate_content(model=LLM_MODEL, contents=prompt)
    rewritten = (response.text or "").strip()
    return rewritten if rewritten else question