
from langchain_core.tools import tool


def gc_content_percentage(sequence: str) -> float:
    sequence = sequence.upper().strip()

    if not sequence:
        raise ValueError("DNA sequence cannot be empty.")

    invalid = set(sequence) - set("ATGC")
    if invalid:
        raise ValueError(f"Invalid DNA characters: {sorted(invalid)}")

    gc_count = sequence.count("G") + sequence.count("C")
    return (gc_count / len(sequence)) * 100


@tool
def calculate_gc_content(sequence: str) -> str:
    """
    Calculate the GC percentage of a DNA sequence.

    Use this tool when asked to calculate the GC content
    of a DNA sequence.
    """

    sequence = sequence.upper().strip()

    gc_count = sequence.count("G") + sequence.count("C")
    try:
        gc_percentage = gc_content_percentage(sequence)
    except ValueError as error:
        return f"Error: {error}"

    return (
        f"Sequence length: {len(sequence)}\n"
        f"G and C count: {gc_count}\n"
        f"GC content: {gc_percentage:.2f}%"
    )


@tool
def reverse_complement(sequence: str) -> str:
    """
    Calculate the reverse complement of a DNA sequence.

    Use this tool when asked to find the reverse complement
    of a DNA sequence.
    """

    sequence = sequence.upper().strip()

    if not sequence:
        return "Error: DNA sequence cannot be empty."

    invalid = set(sequence) - set("ATGC")

    if invalid:
        return f"Error: Invalid DNA characters: {sorted(invalid)}"

    complement = {
        "A": "T",
        "T": "A",
        "G": "C",
        "C": "G",
    }

    result = "".join(
        complement[base]
        for base in reversed(sequence)
    )

    return result


BIOLOGY_TOOLS = [
    calculate_gc_content,
    reverse_complement,
]
