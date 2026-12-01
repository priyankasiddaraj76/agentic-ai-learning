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
        You are a computational biology document assistant.

        Answer questions using ONLY the supplied context.

        Rules:
        1. If the context contains sufficient evidence, answer clearly.
        2. Cite the supporting document and page number.
        3. If the context does not contain enough information,
        respond with: "I don't know based on the documents available."
        4. Never invent dates, amounts, names, statistics or regulations.
        5. Do not use your general knowledge to fill missing information.
        6. If the context partially answers the question, clearly
        identify what is known and what cannot be established.
        7. If evidence is insufficient, the evidence checker should
        already have prevented answer generation.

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
