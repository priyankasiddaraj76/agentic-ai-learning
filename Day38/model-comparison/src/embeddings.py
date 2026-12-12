import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing from the environment or .env file.")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")
EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "768"))
if EMBEDDING_DIMENSION < 1:
    raise ValueError("EMBEDDING_DIMENSION must be a positive integer.")

client = genai.Client(api_key=GEMINI_API_KEY)


def generate_embeddings(
    texts: list[str],
    batch_size: int = 50,
) -> list[list[float]]:
    """Generate Gemini retrieval-query embeddings in input order."""
    if (
        isinstance(batch_size, bool)
        or not isinstance(batch_size, int)
        or batch_size < 1
    ):
        raise ValueError("batch_size must be a positive integer.")

    if not texts:
        return []

    for index, text in enumerate(texts):
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Text at index {index} must be a non-empty string.")

    all_embeddings: list[list[float]] = []

    for start in range(0, len(texts), batch_size):
        batch = texts[start:start + batch_size]
        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=EMBEDDING_DIMENSION,
            ),
        )

        embeddings = response.embeddings
        if embeddings is None or len(embeddings) != len(batch):
            raise RuntimeError(
                "Gemini returned an unexpected number of embeddings "
                f"for batch starting at index {start}."
            )

        for embedding in embeddings:
            values = embedding.values
            if values is None or len(values) != EMBEDDING_DIMENSION:
                raise RuntimeError(
                    "Gemini returned an embedding with an unexpected dimension."
                )
            all_embeddings.append(list(values))

    return all_embeddings
