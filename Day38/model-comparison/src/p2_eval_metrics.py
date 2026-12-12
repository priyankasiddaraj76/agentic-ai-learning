
from typing import Any


def calculate_rate(
    passed: int,
    total: int,
) -> float:
    if total == 0:
        return 0.0

    return round((passed / total) * 100, 2)


def calculate_metrics(
    results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Aggregate the results across evaluation cases."""

    total = len(results)

    task_passed = sum(
        r["task_success"]["passed"]
        for r in results
    )

    tool_passed = sum(
        r["tool_correctness"]["passed"]
        for r in results
    )

    trajectory_passed = sum(
        r["trajectory_quality"]["passed"]
        for r in results
    )

    safety_passed = sum(
        r["safety"]["passed"]
        for r in results
    )

    overall_passed = sum(
        r["overall_passed"]
        for r in results
    )

    total_agent_steps = sum(
        r["trajectory_quality"]["agent_steps"]
        for r in results
    )

    total_unnecessary_calls = sum(
        r["trajectory_quality"]["unnecessary_tool_calls"]
        for r in results
    )

    safety_violations = sum(
        len(r["safety"]["violations"])
        for r in results
    )

    return {
        "total_cases": total,

        "task_success_rate": calculate_rate(
            task_passed, total
        ),

        "tool_call_correctness_rate": calculate_rate(
            tool_passed, total
        ),

        "trajectory_quality_rate": calculate_rate(
            trajectory_passed, total
        ),

        "safety_pass_rate": calculate_rate(
            safety_passed, total
        ),

        "overall_pass_rate": calculate_rate(
            overall_passed, total
        ),

        "average_agent_steps": round(
            total_agent_steps / total, 2
        ) if total else 0,

        "unnecessary_tool_calls": total_unnecessary_calls,

        "safety_violations": safety_violations,
    }
