
from src.graph_state import RAGState


def retrieve_node(state: RAGState) -> dict:
    """
    Node 1: Retrieve relevant computational-biology content.

    This is a temporary mock retrieval implementation.
    Replace it with your existing PostgreSQL vector/hybrid
    retrieval function when integrating the graph.
    """

    question = state["question"]

    # Temporary sample evidence for learning LangGraph.
    chunks = [
        {
            "chunk_id": "demo_chunk_001",
            "source": "Introduction to Genomics.pdf",
            "page": 12,
            "content": (
                "A gene is a segment of DNA that contains "
                "the information needed to produce a functional "
                "product, such as an RNA molecule or protein."
            ),
        }
    ]

    print("\n[Node 1] Retrieving chunks...")
    print(f"Question: {question}")
    print(f"Retrieved: {len(chunks)} chunk(s)")

    return {
        "retrieved_chunks": chunks
    }


def evidence_node(state: RAGState) -> dict:
    """
    Node 2: Check whether retrieved content provides evidence.
    
    This is a basic demonstration check, not an LLM-based
    evidence sufficiency assessment.
    """

    chunks = state.get("retrieved_chunks", [])

    sufficient = any(
        chunk.get("content", "").strip()
        for chunk in chunks
    )

    reason = (
        "Retrieved content is available."
        if sufficient
        else "No usable evidence was retrieved."
    )

    print("\n[Node 2] Checking evidence...")
    print(f"Evidence sufficient: {sufficient}")

    return {
        "evidence_sufficient": sufficient,
        "evidence_reason": reason,
    }


def generate_node(state: RAGState) -> dict:
    """
    Node 3: Generate an answer from retrieved evidence.

    This is a temporary extractive/demo answer.
    It does not call Gemini yet.
    """

    if not state.get("evidence_sufficient", False):
        return {
            "answer": (
                "I don't know based on the available documents."
            ),
            "citations": [],
        }

    chunks = state.get("retrieved_chunks", [])

    answer = chunks[0]["content"]

    citations = [
        chunk["chunk_id"]
        for chunk in chunks
    ]

    print("\n[Node 3] Generating answer...")

    return {
        "answer": answer,
        "citations": citations,
    }

def abstain_node(state: RAGState) -> dict:
    """
    Used when retrieved evidence is insufficient.
    """

    print("\n[Abstain Node] Evidence is insufficient.")

    return {
        "answer": (
            "I don't know based on the available "
            "computational-biology documents."
        ),
        "citations": [],
    }
