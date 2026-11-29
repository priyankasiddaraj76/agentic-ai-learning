from collections.abc import Iterator
from src.evidence_checker import check_evidence

from src.advanced_retriever import advanced_search
from src.conversation.streaming_generator import stream_answer

ABSTENTION_MESSAGE = (
    "I don't know based on the documents available."
)

def answer_question(question: str) -> Iterator[str]:
    # STEP 1: Retrieve relevant chunks.
    chunks = advanced_search(question)

    # STEP 2: Handle empty retrieval.
    if not chunks:
        yield ABSTENTION_MESSAGE
        return

    # STEP 3: Combine retrieved chunk content.
    retrieved_context = "\n\n".join(
        chunk["content"]
        for chunk in chunks
        if chunk.get("content")
    )

    if not retrieved_context.strip():
        yield ABSTENTION_MESSAGE
        return

    # STEP 4: Check evidence sufficiency.
    evidence = check_evidence(question, retrieved_context)

    print("Evidence sufficient:", evidence.sufficient)
    print("Evidence explanation:", evidence.explanation)

    # STEP 5: Abstain if evidence is insufficient.
    if not evidence.sufficient:
        yield ABSTENTION_MESSAGE
        return

    # STEP 6: Generate answer only when evidence is sufficient.
    yield from stream_answer(question, chunks)