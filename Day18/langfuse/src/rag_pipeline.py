from collections.abc import Iterator
from src.evidence_checker import check_evidence

from src.advanced_retriever import advanced_search
from src.conversation.streaming_generator import stream_answer

from src.observability import langfuse

ABSTENTION_MESSAGE = (
    "I don't know based on the documents available."
)

def answer_question(question: str) -> Iterator[str]:

    # ROOT TRACE: one complete user request.
    with langfuse.start_as_current_observation(
        as_type="span",
        name="p1-rag-request",
        input={"question": question},
        metadata={
            "application": "P1",
            "pipeline_version": "day-18"
        }
    ) as trace:
        try:
            # SPAN 1: Retrieval.
            with langfuse.start_as_current_observation(
                as_type="span",
                name="hybrid-retrieval",
                input={"question": question}
            ) as retrieval_span:
                chunks = advanced_search(question)
                retrieval_span.update(
                    output={
                        "retrieved_count": len(chunks),
                        "chunks": [
                            {
                                "id": chunk.get("id"),
                                "content": chunk.get("content"),
                                "score": chunk.get("score"),
                                "source": chunk.get("source"),
                                "page_number": chunk.get("page_number")
                            }
                            for chunk in chunks
                        ]
                    }
                )

            if not chunks:
                trace.update(
                    output={
                        "answer": ABSTENTION_MESSAGE,
                        "reason": "No chunks retrieved"
                    }
                )
                yield ABSTENTION_MESSAGE
                return

            retrieved_context = "\n\n".join(
                chunk["content"]
                for chunk in chunks
                if chunk.get("content")
            )

            if not retrieved_context.strip():
                trace.update(
                    output={
                        "answer": ABSTENTION_MESSAGE,
                        "reason": "Retrieved chunks contained no text"
                    }
                )

                yield ABSTENTION_MESSAGE
                return

            # SPAN 2: Evidence sufficiency check.

            # The Gemini instrumentation captures the model call.
            # This span records the decision in the RAG workflow.
            with langfuse.start_as_current_observation(
                as_type="span",
                name="evidence-decision",
                input={
                    "question": question,
                    "retrieved_context": retrieved_context
                }
            ) as evidence_span:
                evidence = check_evidence(question, retrieved_context)
                evidence_span.update(
                    output={
                        "sufficient": evidence.sufficient,
                        "explanation": evidence.explanation
                    }
                )

            if not evidence.sufficient:
                trace.update(
                    output={
                        "answer": ABSTENTION_MESSAGE,
                        "reason": evidence.explanation
                    }
                )
                yield ABSTENTION_MESSAGE
                return

            # SPAN 3: Answer generation.
            answer_parts = []
            for token in stream_answer(question, chunks):
                answer_parts.append(token)
                yield token

            final_answer = "".join(answer_parts)

            trace.update(
                output={
                    "answer": final_answer,
                    "retrieved_count": len(chunks),
                    "evidence_sufficient": True
                }
            )

        except Exception as exc:
            trace.update(
                level="ERROR",
                status_message=str(exc)
            )
            raise
        finally:
            langfuse.flush()