
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from src.hitl_graph import build_hitl_graph


def create_graph():
    checkpointer = InMemorySaver()
    graph = build_hitl_graph(checkpointer)
    return graph


def test_graph_pauses_for_approval():

    graph = create_graph()

    config = {
        "configurable": {
            "thread_id": "test-pause-001"
        }
    }

    result = graph.invoke(
        {"sequence": "ATGCGATACG"},
        config
    )

    assert "__interrupt__" in result
    assert result["__interrupt__"][0].value["message"] == (
        "Human approval required before execution."
    )


def test_approve_action():

    graph = create_graph()

    config = {
        "configurable": {
            "thread_id": "test-approve-001"
        }
    }

    graph.invoke(
        {"sequence": "ATGCGATACG"},
        config
    )

    result = graph.invoke(
        Command(resume={"decision": "approve"}),
        config
    )

    assert result["status"] == "completed"
    assert result["approved_parameters"]["sequence"] == "ATGCGATACG"
    assert result["execution_result"] is not None


def test_reject_action():

    graph = create_graph()

    config = {
        "configurable": {
            "thread_id": "test-reject-001"
        }
    }

    graph.invoke(
        {"sequence": "ATGCGATACG"},
        config
    )

    result = graph.invoke(
        Command(resume={"decision": "reject"}),
        config
    )

    assert result["status"] == "rejected"
    assert result["execution_result"] == "Action cancelled by human."


def test_edit_action():

    graph = create_graph()

    config = {
        "configurable": {
            "thread_id": "test-edit-001"
        }
    }

    graph.invoke(
        {"sequence": "ATGCGATACG"},
        config
    )

    result = graph.invoke(
        Command(
            resume={
                "decision": "edit",
                "edited_parameters": {
                    "sequence": "ACGTTAGC"
                }
            }
        ),
        config
    )

    assert result["status"] == "completed"
    assert result["approved_parameters"]["sequence"] == "ACGTTAGC"
    assert result["execution_result"] is not None
