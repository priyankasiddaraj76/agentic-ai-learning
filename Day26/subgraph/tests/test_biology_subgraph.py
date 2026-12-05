import pytest

from src.agent_tools import calculate_gc_content
from src.biology_subgraph import build_biology_subgraph


def test_biology_subgraph_returns_numeric_gc_content():
    result = build_biology_subgraph().invoke(
        {"sequence": "ATGCGATACG"}
    )

    assert result["gc_content"] == 50.0
    assert result["summary"] == (
        "DNA sequence length: 10 bases. GC content: 50.00%."
    )


def test_biology_subgraph_rejects_invalid_sequence():
    with pytest.raises(ValueError, match="Only A, C, G and T"):
        build_biology_subgraph().invoke(
            {"sequence": "ATGCN"}
        )


def test_gc_content_tool_keeps_readable_result():
    result = calculate_gc_content.invoke(
        {"sequence": "ATGCGATACG"}
    )

    assert result == (
        "Sequence length: 10\n"
        "G and C count: 5\n"
        "GC content: 50.00%"
    )
