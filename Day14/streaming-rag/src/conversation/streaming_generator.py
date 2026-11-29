from google import genai
from src.config import GEMINI_API_KEY, LLM_MODEL

client = genai.Client(api_key = GEMINI_API_KEY)

def build_prompt(question: str, chunks: list[dict]) -> str:
    context_parts = []

    for index, chunk in enumerate(chunks, start=1):
        context_parts.append(
            f"""
            [SOURCE {index}]
            Document: {chunk.get('title', 'Unknown document')}
            Page: {chunk.get('page_number', 'Unknown')}
            Content:
            {chunk['content']}
            """
        )

    context = "\n".join(context_parts)

    return f"""
        You are a regulatory document assistant.

        Answer the user's question using only the provided document context.

        Rules:
        1. Do not invent regulatory requirements.
        2. If the context does not contain the answer, say so.
        3. Explain the answer clearly.
        4. Cite supporting sources using [1], [2], etc.
        5. Only use citation numbers corresponding to the provided sources.
        6. Distinguish between what a source explicitly states and your explanation.

        Question:
        {question}

        Document context:
        {context}

        Answer:
        """

def stream_answer(question: str, chunks: list[dict]):
    prompt = build_prompt(question, chunks)

    response_stream = client.models.generate_content_stream(model=LLM_MODEL, contents=prompt)

    for response in response_stream:
        if response.text:
            yield response.text
