
from langgraph.graph import StateGraph, START, END

from src.graph_state import RAGState
from src.graph_nodes import (
    retrieve_node,
    evidence_node,
    generate_node,
    abstain_node
)

def route_after_evidence(state: RAGState) -> str:
    """
    Conditional routing function.

    Selects the next node based on evidence sufficiency.
    """

    if state.get("evidence_sufficient", False):
        return "generate"

    return "abstain"


def build_graph():
    # 1. Create graph using the shared state schema
    builder = StateGraph(RAGState)

    # 2. Register nodes
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("check_evidence", evidence_node)
    builder.add_node("generate", generate_node)
    builder.add_node("abstain", abstain_node)

    # 3. Define edges
    builder.add_edge(START, "retrieve")
    builder.add_edge("retrieve", "check_evidence")

    # Conditional edge
    builder.add_conditional_edges(
        "check_evidence",
        route_after_evidence,
        {
            "generate": "generate", 
            "abstain": "abstain",
        },
    )

    builder.add_edge("generate", END)
    builder.add_edge("abstain", END)

    # 4. Compile graph
    return builder.compile()


# Compiled graph
rag_graph = build_graph()


if __name__ == "__main__":
    # 5. Invoke graph
    result = rag_graph.invoke({
        "question": "What is a gene?"
    })

    print("\n========== FINAL RESULT ==========")
    print("Answer:", result["answer"])
    print("Citations:", result["citations"])
