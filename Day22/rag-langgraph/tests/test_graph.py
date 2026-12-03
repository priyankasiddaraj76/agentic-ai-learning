
from src.graph import rag_graph


def test_graph_returns_answer_and_citations():
    result = rag_graph.invoke({
        "question": "What is a gene?"
    })

    assert result["answer"]
    assert isinstance(result["citations"], list)


def test_graph_returns_all_expected_state_fields():
    result = rag_graph.invoke({
        "question": "What is a gene?"
    })

    assert "question" in result
    assert "retrieved_chunks" in result
    assert "evidence_sufficient" in result
    assert "answer" in result
    assert "citations" in result
