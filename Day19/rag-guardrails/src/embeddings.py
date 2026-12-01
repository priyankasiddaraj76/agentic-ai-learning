from google import genai
from google.genai import types

from src.config import (GEMINI_API_KEY, EMBEDDING_DIMENSION, EMBEDDING_MODEL)

client = genai.Client(api_key = GEMINI_API_KEY)

def generate_embeddings(texts: list[str], batch_size: int=50) -> list[list[float]]:
    """
    Generate Gemini embeddings for a list of document chunks.

    Returns embeddings in the same order as the input texts.
    """

    if not texts:
        return []

    all_embeddings = []

    for start in range(0, len(texts), batch_size):
        batch = texts[start:start+batch_size]

        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=EMBEDDING_DIMENSION
            ))

        batch_embeddings = [item.values for item in response.embeddings]

        if len(batch_embeddings) != len(batch):
             raise ValueError(
                "Gemini returned an unexpected number of embeddings"
            )

        all_embeddings.extend(batch_embeddings)

    return all_embeddings


def generate_embedding(
    text: str,
    task_type: str = "RETRIEVAL_QUERY",
) -> list[float]:
    """Generate one embedding, typically for a retrieval query."""
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text,
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=EMBEDDING_DIMENSION,
        ),
    )

    if len(response.embeddings) != 1:
        raise ValueError("Gemini returned an unexpected number of embeddings")

    return response.embeddings[0].values