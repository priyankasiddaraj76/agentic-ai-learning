# defines the shared state schema

from typing import TypedDict, Any


class RAGState(TypedDict, total=False):
    # Input
    question: str

    # Node 1 output
    retrieved_chunks: list[dict[str, Any]]

    # Node 2 output
    evidence_sufficient: bool
    evidence_reason: str

    # Node 3 output
    answer: str
    citations: list[str]
