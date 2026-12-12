
# src/p2_state.py

from typing import Any, TypedDict


class P2State(TypedDict, total=False):

    # Workflow identity
    thread_id: str

    # Exception information
    exception_id: str
    exception_type: str
    current_status: str
    observations: str

    # Specialist agent outputs
    triage_result: dict[str, Any]

    policy_lookup: dict[str, Any]
    investigation_result: dict[str, Any]

    resolver_proposal: dict[str, Any]

    # Action preparation
    action_args: dict[str, Any]
    action_preview: dict[str, Any] | None

    # Human approval
    human_review: dict[str, Any]
    review_decision: str | None
    review_feedback: str
    review_count: int

    # Actual write result
    action_result: dict[str, Any]

    # Supervisor
    next_step: str
    route_reason: str

    # Final output
    final_report: str
