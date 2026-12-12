from src.p2_event_stream import (
    encode_sse,
    graph_event_to_ui_event,
)


def test_encode_sse():
    result = encode_sse(
        "run_started",
        {"thread_id": "thread-1"},
    )

    assert "event: run_started" in result
    assert '"thread_id": "thread-1"' in result


def test_convert_triage_event():
    event = {
        "type": "updates",
        "data": {
            "triage": {
                "triage_result": {
                    "severity": "HIGH"
                }
            }
        },
        "metadata": {
            "langgraph_node": "triage"
        },
    }

    result = graph_event_to_ui_event(event)

    assert result["event_type"] == "step_update"
    assert result["node"] == "triage"
    assert result["status"] == "completed"


def test_ignore_non_update_event():
    event = {
        "type": "metadata",
        "data": {"run_id": "123"},
        "metadata": {},
    }

    assert graph_event_to_ui_event(event) is None