from collections.abc import Iterator
from src.evidence_checker import check_evidence

from src.advanced_retriever import advanced_search
from src.conversation.streaming_generator import stream_answer

from src.observability import langfuse

from src.guardrails.pii_redactor import redact_pii
from src.guardrails.injection_detector import detect_prompt_injection
from src.guardrails.scope_checker import is_in_scope
from src.guardrails.output_validator import validate_answer

OUT_OF_SCOPE_MESSAGE = (
    "I can help with computational-biology questions supported "
    "by my document collection. This question appears "
    "to be outside that scope."
)

def answer_question(question: str) -> Iterator[str]:

    # 1. Redact user question before external processing.
    safe_question = redact_pii(question)

    # 2. Scope check.
    if not is_in_scope(safe_question):
        return {
            "answer": OUT_OF_SCOPE_MESSAGE,
            "citation_ids": [],
            "refusal": True,
            "refusal_reason": "OUT_OF_SCOPE",
        }

    # 3. Retrieve chunks using your existing retrieval code.
    chunks = advanced_search(safe_question, rewrite=False)

    if not chunks:
        return {
            "answer": "I don't know based on the available documents.",
            "citation_ids": [],
            "refusal": True,
            "refusal_reason": "INSUFFICIENT_EVIDENCE",
        }

    # 4. Redact PII and flag suspicious document content.
    safe_chunks = []
    suspicious_documents = []

    for chunk in chunks:
        safe_chunk = dict(chunk)

        safe_chunk["content"] = redact_pii(
            chunk["content"]
        )

        injection_result = detect_prompt_injection(
            safe_chunk["content"]
        )

        if injection_result["suspicious"]:
            suspicious_documents.append(
                safe_chunk.get("id")
            )

        safe_chunks.append(safe_chunk)

    # 5. Check evidence sufficiency using your Day 16 module.
    # Pass only redacted question and redacted document text.
    retrieved_context = "\n\n".join(
        chunk["content"] for chunk in safe_chunks
    )

    evidence = check_evidence(
        safe_question,
        retrieved_context,
    )

    if not evidence.sufficient:
        return {
            "answer": "I don't know based on the available documents.",
            "citation_ids": [],
            "refusal": True,
            "refusal_reason": "INSUFFICIENT_EVIDENCE",
        }

    # 6. Generate structured response using your existing
    # Gemini generation module. Add the security instructions
    # from Step 4 to its system prompt.
    payload = stream_answer(
        question=safe_question,
        chunks=safe_chunks,
    )

     # 7. Validate model output and citations.
    allowed_chunk_ids = {
        str(chunk["id"]) for chunk in safe_chunks
    }

    validated = validate_answer(
        payload,
        allowed_chunk_ids,
    )

    # 8. Return only validated output.
    return validated.model_dump()