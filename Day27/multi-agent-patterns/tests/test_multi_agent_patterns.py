
from src.multi_agent_patterns import (
    build_router_graph,
    build_planner_executor_graph,
    build_specialist_graph,
)


def test_router_selects_sequence_specialist():
    graph = build_router_graph()

    result = graph.invoke({
        "question": "Calculate GC content of this DNA sequence",
        "sequence": "ATGC",
    })

    assert result["selected_specialist"] == "sequence"
    assert "GC content: 50.0%" in result["answer"]


def test_router_selects_genomics_specialist():
    graph = build_router_graph()

    result = graph.invoke({
        "question": "Explain what a gene is",
    })

    assert result["selected_specialist"] == "genomics"
    assert "Genomics specialist" in result["answer"]


def test_router_selects_statistics_specialist():
    graph = build_router_graph()

    result = graph.invoke({
        "question": "Calculate the mean of my measurements",
    })

    assert result["selected_specialist"] == "statistics"


def test_planner_executor_runs_all_steps():
    graph = build_planner_executor_graph()

    result = graph.invoke({
        "question": "Analyze this DNA sequence",
        "sequence": "ATGC",
    })

    assert len(result["plan"]) == 3
    assert len(result["step_results"]) == 3
    assert "GC content: 50.0%" in result["final_answer"]
    assert "Reverse complement: GCAT" in result["final_answer"]


def test_planner_stops_after_invalid_sequence():
    graph = build_planner_executor_graph()

    result = graph.invoke({
        "question": "Analyze this DNA sequence",
        "sequence": "ATGX",
    })

    assert len(result["step_results"]) == 1
    assert "Invalid DNA sequence" in result["final_answer"]


def test_specialists_all_contribute():
    graph = build_specialist_graph()

    result = graph.invoke({
        "question": "Analyze this DNA sequence",
        "sequence": "ATGC",
    })

    assert "Genomics:" in result["combined_answer"]
    assert "Sequence analysis:" in result["combined_answer"]
    assert "Statistics:" in result["combined_answer"]
