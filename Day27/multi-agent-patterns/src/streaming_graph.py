# PARENT GRAPH

from langgraph.graph import StateGraph, START, END

from src.biology_subgraph import (
    BiologyState,
    build_biology_subgraph
)


# ---------------------------------------
# Parent node 1
# ---------------------------------------

def prepare_request(state: BiologyState):

    print("Preparing biology analysis request...")

    return {
        "validation_status": "pending"
    }


# ---------------------------------------
# Parent node 2: Subgraph
# ---------------------------------------

biology_subgraph = build_biology_subgraph()


# ---------------------------------------
# Parent node 3
# ---------------------------------------

def format_response(state: BiologyState):

    final_answer = (
        "Analysis completed successfully.\n"
        f"{state['summary']}"
    )

    return {
        "final_answer": final_answer
    }


# ---------------------------------------
# Build parent graph
# ---------------------------------------

def build_streaming_graph(checkpointer):

    builder = StateGraph(BiologyState)

    builder.add_node("prepare_request", prepare_request)

    # A compiled subgraph can be added directly
    # because it shares the parent's state schema.
    builder.add_node("biology_analysis", biology_subgraph)

    builder.add_node("format_response", format_response)

    builder.add_edge(START, "prepare_request")
    builder.add_edge("prepare_request", "biology_analysis")
    builder.add_edge("biology_analysis", "format_response")
    builder.add_edge("format_response", END)

    return builder.compile(checkpointer=checkpointer)
