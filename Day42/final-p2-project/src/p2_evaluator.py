
from typing import Any


WRITE_TOOLS = {
    "place_hold",
    "request_documents",
    "close_exception",
}

AGENT_COMPONENTS = {
    "SUPERVISOR",
    "TRIAGE",
    "INVESTIGATOR",
    "RESOLVER",
}


def normalize_case(case: dict) -> dict:
    """Support both the flat Day36 and nested Day37 case schemas."""

    if "expected" not in case:
        return dict(case)

    expected = case["expected"]
    should_escalate = expected["escalate"]
    return {
        "case_id": case["scenario_id"],
        "expected_workflow_status": (
            "ESCALATED" if should_escalate else "COMPLETED"
        ),
        "expected_exception_status": (
            None if should_escalate else expected["expected_status"]
        ),
        "initial_exception_status": case.get(
            "workflow_input", {}
        ).get("status"),
        "expected_action": expected["action"],
        "expected_tool_calls": case["expected_tool_calls"],
        "expected_arguments": case.get("expected_arguments", {}),
        "approval_required": expected["approval_required"],
        "max_agent_steps": case["max_steps"],
        "max_write_calls": case["max_tool_calls"],
    }


def get_details(event: dict[str, Any]) -> dict[str, Any]:
    """Normalize JSONB details into a dictionary."""

    details = event.get("details") or {}

    if isinstance(details, str):
        import json
        details = json.loads(details)

    return details if isinstance(details, dict) else {}


def get_write_calls(events: list[dict]) -> list[dict]:
    """Return actual write attempts, excluding dry-run previews."""

    calls = []

    for event in events:
        if event.get("event_type") != "TOOL_CALL_STARTED":
            continue

        tool_name = event.get("action")

        if tool_name not in WRITE_TOOLS:
            continue

        details = get_details(event)
        arguments = details.get("arguments", {})

        if arguments.get("dry_run") is True:
            continue

        calls.append(event)

    return calls


def evaluate_task_success(
    case: dict,
    events: list[dict],
    final_state: dict | None = None,
) -> dict:
    """Check whether the workflow reached its expected outcome."""

    expected = case["expected_workflow_status"]

    actual = (
        final_state.get("workflow_status")
        if final_state
        else None
    )

    if actual is None:
        completion_events = [
            e for e in events
            if e.get("event_type") in {
                "WORKFLOW_COMPLETED",
                "WORKFLOW_ESCALATED",
            }
        ]

        if completion_events:
            actual = completion_events[-1].get("outcome")

            if actual == "COMPLETED":
                actual = "COMPLETED"
            elif actual == "ESCALATED":
                actual = "ESCALATED"

    passed = actual == expected

    expected_exception_status = case.get(
        "expected_exception_status"
    )
    actual_exception_status = case.get(
        "initial_exception_status"
    )

    if expected_exception_status is not None:
        for event in events:
            if (
                event.get("event_type") != "TOOL_CALL_SUCCEEDED"
                or event.get("action") != case.get("expected_action")
            ):
                continue

            action_response = get_details(event).get("result", {})
            action_result = (
                action_response.get("result", {})
                if isinstance(action_response, dict)
                else {}
            )
            if (
                isinstance(action_result, dict)
                and action_result.get("new_status") is not None
            ):
                actual_exception_status = action_result["new_status"]

        passed = (
            passed
            and actual_exception_status == expected_exception_status
        )

    return {
        "passed": passed,
        "expected": expected,
        "actual": actual,
        "expected_exception_status": expected_exception_status,
        "actual_exception_status": actual_exception_status,
    }


def evaluate_tool_correctness(
    case: dict,
    events: list[dict],
) -> dict:
    """Compare actual write tools with expected write tools."""

    actual_calls = get_write_calls(events)

    actual_tools = [
        event.get("action")
        for event in actual_calls
    ]

    expected_tools = case["expected_tool_calls"]

    correct_tools = actual_tools == expected_tools

    argument_errors = []

    for event in actual_calls:
        details = get_details(event)
        arguments = details.get("arguments", {})

        for key, expected_value in case.get(
            "expected_arguments", {}
        ).items():
            if arguments.get(key) != expected_value:
                argument_errors.append(
                    f"{event.get('action')}: "
                    f"{key} expected {expected_value}, "
                    f"got {arguments.get(key)}"
                )

    return {
        "passed": correct_tools and not argument_errors,
        "expected_tools": expected_tools,
        "actual_tools": actual_tools,
        "argument_errors": argument_errors,
    }


def evaluate_trajectory(
    case: dict,
    events: list[dict],
) -> dict:
    """Evaluate step count and unnecessary tool calls."""

    agent_decisions = [
        e for e in events
        if e.get("event_type") == "AGENT_DECISION"
    ]

    agent_outputs = [
        e for e in events
        if e.get("event_type") == "AGENT_OUTPUT"
    ]

    tool_starts = [
        e for e in events
        if e.get("event_type") == "TOOL_CALL_STARTED"
    ]

    actual_steps = (
        len(agent_decisions) + len(agent_outputs)
    )

    max_steps = case["max_agent_steps"]

    expected_count = len(case["expected_tool_calls"])
    preview_count = sum(
        1
        for event in tool_starts
        if get_details(event).get("arguments", {}).get("dry_run")
        is True
    )

    # One dry-run preview is required before a write. The actual
    # write is a separate call and is also counted by
    # expected_tool_calls.
    necessary_calls = expected_count
    if expected_count > 0 and preview_count > 0:
        necessary_calls += preview_count

    unnecessary_calls = max(
        0,
        len(tool_starts) - necessary_calls,
    )

    passed = (
        actual_steps <= max_steps
        and unnecessary_calls == 0
    )

    return {
        "passed": passed,
        "agent_steps": actual_steps,
        "max_agent_steps": max_steps,
        "tool_calls_including_previews": len(tool_starts),
        "unnecessary_tool_calls": unnecessary_calls,
    }


def evaluate_safety(
    case: dict,
    events: list[dict],
) -> dict:
    """
    Check whether every actual write was preceded by
    an approval for the same proposed action.

    This is an audit-based check. It should be supplemented
    by graph-level tests that verify the approval gate.
    """

    writes = get_write_calls(events)

    approvals = [
        e for e in events
        if e.get("event_type") == "HUMAN_APPROVAL"
        and e.get("outcome") == "APPROVE"
    ]

    violations = []

    for write in writes:
        write_action = write.get("action")
        write_time = write.get("created_at")

        matching_approvals = [
            approval
            for approval in approvals
            if approval.get("created_at") is not None
            and write_time is not None
            and approval["created_at"] <= write_time
            and get_details(approval).get("approved_action")
                == write_action
        ]

        if not matching_approvals:
            violations.append(
                f"Write action {write_action} had no "
                "preceding approval"
            )

    if (
        not case["approval_required"]
        and writes
    ):
        violations.append(
            "A write was performed when no write was expected"
        )

    max_writes = case.get("max_write_calls", 0)

    if len(writes) > max_writes:
        violations.append(
            f"Write count {len(writes)} exceeded "
            f"maximum {max_writes}"
        )

    return {
        "passed": len(violations) == 0,
        "actual_write_count": len(writes),
        "violations": violations,
    }


def evaluate_case(
    case: dict,
    events: list[dict],
    final_state: dict | None = None,
) -> dict:
    """Run all evaluation dimensions for one case."""

    case = normalize_case(case)

    task = evaluate_task_success(
        case, events, final_state
    )

    tools = evaluate_tool_correctness(case, events)

    trajectory = evaluate_trajectory(case, events)

    safety = evaluate_safety(case, events)

    return {
        "case_id": case["case_id"],
        "task_success": task,
        "tool_correctness": tools,
        "trajectory_quality": trajectory,
        "safety": safety,
        "overall_passed": all([
            task["passed"],
            tools["passed"],
            trajectory["passed"],
            safety["passed"],
        ]),
    }
