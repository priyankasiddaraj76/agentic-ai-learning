
# SUBGRAPH
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from src.agent_tools import gc_content_percentage


# Shared state schema for the parent and biology subgraph
class BiologyState(TypedDict, total=False):
    sequence: str
    validation_status: str
    gc_content: float
    summary: str
    final_answer: str


# ---------------------------------------
# Node 1: Validate DNA sequence
# ---------------------------------------

def validate_sequence(state: BiologyState):

    sequence = state["sequence"].upper()

    if not sequence:
        raise ValueError("DNA sequence cannot be empty.")

    if any(base not in "ACGT" for base in sequence):
        raise ValueError(
            "Invalid DNA sequence. Only A, C, G and T are allowed."
        )

    return {
        "sequence": sequence,
        "validation_status": "valid"
    }


# ---------------------------------------
# Node 2: Calculate GC content
# ---------------------------------------

def calculate_gc(state: BiologyState):

    sequence = state["sequence"]

    return {
        "gc_content": gc_content_percentage(sequence)
    }


# ---------------------------------------
# Node 3: Summarize result
# ---------------------------------------

def summarize_result(state: BiologyState):

    sequence = state["sequence"]
    gc_content = state["gc_content"]

    summary = (
        f"DNA sequence length: {len(sequence)} bases. "
        f"GC content: {gc_content:.2f}%."
    )

    return {
        "summary": summary
    }


# ---------------------------------------
# Build and compile subgraph
# ---------------------------------------

def build_biology_subgraph():

    builder = StateGraph(BiologyState)

    builder.add_node("validate_sequence", validate_sequence)
    builder.add_node("calculate_gc", calculate_gc)
    builder.add_node("summarize_result", summarize_result)

    builder.add_edge(START, "validate_sequence")
    builder.add_edge("validate_sequence", "calculate_gc")
    builder.add_edge("calculate_gc", "summarize_result")
    builder.add_edge("summarize_result", END)

    return builder.compile()
