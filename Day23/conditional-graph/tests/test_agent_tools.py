
from src.agent_tools import (
    calculate_gc_content,
    reverse_complement,
)


def test_gc_content():
    result = calculate_gc_content.invoke({
        "sequence": "ATGC"
    })

    assert "50.00%" in result


def test_reverse_complement():
    result = reverse_complement.invoke({
        "sequence": "ATGC"
    })

    assert result == "GCAT"


def test_invalid_dna_sequence():
    result = calculate_gc_content.invoke({
        "sequence": "ATGX"
    })

    assert "Invalid DNA characters" in result
