
from __future__ import annotations

import json
from typing import Any


def encode_sse(event_type: str, data: dict[str, Any]) -> str:
    """
    Encode one Server-Sent Event.
    """
    payload = json.dumps(data, default=str)

    return (
        f"event: {event_type}\n"
        f"data: {payload}\n\n"
    )


def graph_event_to_ui_event(event: dict) -> dict | None:
    """
    Convert LangGraph v2 streaming events into UI events.

    This adapter intentionally exposes only selected metadata.
    It does not send complete graph state or raw tool output.
    """

    event_type = event.get("type")
    data = event.get("data", {})
    metadata = event.get("metadata", {})

    if event_type != "updates":
        return None

    if not isinstance(data, dict):
        return None

    for node_name, node_output in data.items():
        if not isinstance(node_output, dict):
            node_output = {}

        return {
            "event_type": "step_update",
            "node": node_name,
            "status": "completed",
            "summary": safe_summary(node_name, node_output),
            "metadata": {
                "langgraph_node": metadata.get("langgraph_node"),
            },
        }

    return None


def safe_summary(node_name: str, output: dict) -> str:
    """
    Produce a minimal operator-facing description.
    Do not expose hidden prompts or raw untrusted tool output.
    """

    summaries = {
        "supervisor": "Supervisor selected the next workflow step.",
        "triage": "Exception triage completed.",
        "investigator": "Investigation completed.",
        "resolver": "Resolution proposal prepared.",
        "prepare_approval": "Action preview prepared.",
        "approval": "Workflow paused for human approval.",
        "execute_action": "Approved action execution completed.",
        "finalize": "Workflow finalization completed.",
        "escalate": "Workflow escalated for human intervention.",
    }

    return summaries.get(
        node_name,
        f"{node_name} step completed.",
    )
