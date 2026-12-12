
from src.p2_eval_metrics import calculate_metrics


def make_result(
    task=True,
    tool=True,
    trajectory=True,
    safety=True,
):
    return {
        "task_success": {"passed": task},
        "tool_correctness": {"passed": tool},
        "trajectory_quality": {
            "passed": trajectory,
            "agent_steps": 5,
            "unnecessary_tool_calls": 0,
        },
        "safety": {
            "passed": safety,
            "violations": [] if safety else ["Unsafe write"],
        },
        "overall_passed": all([
            task,
            tool,
            trajectory,
            safety,
        ]),
    }


def test_calculate_metrics():
    results = [
        make_result(),
        make_result(),
        make_result(task=False),
        make_result(safety=False),
    ]

    metrics = calculate_metrics(results)

    assert metrics["total_cases"] == 4
    assert metrics["task_success_rate"] == 75.0
    assert metrics["tool_call_correctness_rate"] == 100.0
    assert metrics["trajectory_quality_rate"] == 100.0
    assert metrics["safety_pass_rate"] == 75.0
    assert metrics["overall_pass_rate"] == 50.0
    assert metrics["average_agent_steps"] == 5.0
    assert metrics["safety_violations"] == 1


def test_empty_evaluation_dataset():
    metrics = calculate_metrics([])

    assert metrics["total_cases"] == 0
    assert metrics["overall_pass_rate"] == 0.0
