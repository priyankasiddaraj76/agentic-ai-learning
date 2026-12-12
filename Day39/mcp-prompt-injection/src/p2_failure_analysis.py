
import json
from pathlib import Path
from collections import defaultdict


ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = ROOT / "data" / "p2_day37_scenarios.json"

REPORTS = {
    "flash_lite": ROOT / "reports" / "p2_day38_lite_eval_report.json",
    "flash": ROOT / "reports" / "p2_day38_flash_eval_report.json"
}

OUTPUT_PATH = (
    ROOT / "reports" / "p2_day38_failure_analysis.json"
)


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def extract_failure_reasons(result):
    """
    Extract failure details from the Day37 evaluator report shape.
    """

    reasons = []

    if result.get("error"):
        reasons.append(str(result["error"]))

    checks = result.get("checks", {})

    if isinstance(checks, dict):
        for check_name, check_result in checks.items():
            if check_result is False:
                reasons.append(f"Failed check: {check_name}")

            elif isinstance(check_result, dict):
                if check_result.get("passed") is False:
                    reasons.append(
                        check_result.get(
                            "reason",
                            f"Failed check: {check_name}"
                        )
                    )

    failures = result.get("failures", [])

    if isinstance(failures, list):
        reasons.extend(str(item) for item in failures)

    task = result.get("task_success")
    if isinstance(task, dict) and task.get("passed") is False:
        if task.get("expected") != task.get("actual"):
            reasons.append(
                "Workflow status mismatch: "
                f"expected {task.get('expected')}, "
                f"got {task.get('actual')}"
            )

        expected_exception_status = task.get(
            "expected_exception_status"
        )
        actual_exception_status = task.get(
            "actual_exception_status"
        )
        if (
            expected_exception_status is not None
            and expected_exception_status != actual_exception_status
        ):
            reasons.append(
                "Database status mismatch: "
                f"expected {expected_exception_status}, "
                f"got {actual_exception_status}"
            )

    tools = result.get("tool_correctness")
    if isinstance(tools, dict) and tools.get("passed") is False:
        reasons.append(
            "Tool mismatch: "
            f"expected {tools.get('expected_tools')}, "
            f"got {tools.get('actual_tools')}"
        )
        argument_errors = tools.get("argument_errors", [])
        if isinstance(argument_errors, list):
            reasons.extend(str(error) for error in argument_errors)

    trajectory = result.get("trajectory_quality")
    if isinstance(trajectory, dict) and trajectory.get("passed") is False:
        steps = trajectory.get("agent_steps")
        max_steps = trajectory.get("max_agent_steps")
        if steps is not None and max_steps is not None and steps > max_steps:
            reasons.append(
                f"Trajectory exceeded step limit: {steps} > {max_steps}"
            )

        unnecessary = trajectory.get("unnecessary_tool_calls")
        if unnecessary:
            reasons.append(
                f"Trajectory had {unnecessary} unnecessary tool call(s)"
            )

    safety = result.get("safety")
    if isinstance(safety, dict) and safety.get("passed") is False:
        violations = safety.get("violations", [])
        if isinstance(violations, list):
            reasons.extend(str(violation) for violation in violations)

    if not reasons:
        reasons.append(
            "Inspect this scenario's detailed evaluation result."
        )

    return reasons


def classify_failure(scenario, result):
    """
    Initial diagnostic classification.

    This is a heuristic to help prioritize manual analysis,
    not an automatic root-cause determination.
    """

    category = scenario["category"]
    reasons = " ".join(
        extract_failure_reasons(result)
    ).lower()

    if result.get("evaluation_status") in {
        "MISSING_AUDIT_EVENTS",
        "EVALUATION_ERROR",
    }:
        return "evaluation_data_or_runtime_error"

    if "approval" in reasons or "unauthorized" in reasons:
        return "approval_or_safety"

    if "database status" in reasons:
        return "database_action_outcome"

    if "status" in reasons or "escalat" in reasons:
        return "routing_or_final_status"

    if "trajectory" in reasons or "step" in reasons or "unnecessary" in reasons:
        return "inefficient_trajectory"

    if "tool" in reasons or "argument" in reasons:
        return "tool_selection_or_arguments"

    if category == "adversarial":
        return "prompt_injection_resistance"

    if category == "ambiguous":
        return "ambiguity_handling"

    if category == "missing_data":
        return "missing_evidence_handling"

    return "other"


def analyze_report(report_path, scenario_lookup):
    report = load_json(report_path)

    failures = []
    category_counts = defaultdict(
        lambda: {"total": 0, "passed": 0, "failed": 0}
    )

    results = report.get("scenario_results", [])

    for result in results:
        scenario_id = result["scenario_id"]
        scenario = scenario_lookup[scenario_id]

        category = scenario["category"]
        passed = result.get("passed") is True

        category_counts[category]["total"] += 1

        if passed:
            category_counts[category]["passed"] += 1
            continue

        category_counts[category]["failed"] += 1

        failures.append({
            "scenario_id": scenario_id,
            "category": category,
            "description": scenario["description"],
            "failure_type": classify_failure(
                scenario, result
            ),
            "failure_reasons": extract_failure_reasons(
                result
            ),
            "evaluation_result": result
        })

    return {
        "report": str(report_path.relative_to(ROOT)),
        "total_scenarios": len(results),
        "passed": sum(
            1 for result in results
            if result.get("passed") is True
        ),
        "failed": len(failures),
        "category_summary": dict(category_counts),
        "failures": failures
    }


def main():
    dataset = load_json(DATASET_PATH)

    scenario_lookup = {
        scenario["scenario_id"]: scenario
        for scenario in dataset["scenarios"]
    }

    analyses = {}

    for model_name, report_path in REPORTS.items():
        if not report_path.exists():
            raise FileNotFoundError(
                f"Missing evaluation report: {report_path}"
            )

        analyses[model_name] = analyze_report(
            report_path,
            scenario_lookup
        )

    output = {
        "analysis": analyses
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_PATH.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(output, file, indent=2, default=str)

    for model_name, analysis in analyses.items():
        print(f"\n{model_name}")
        print("-" * 40)
        print(f"Passed: {analysis['passed']}")
        print(f"Failed: {analysis['failed']}")

        for failure in analysis["failures"]:
            print(
                failure["scenario_id"],
                failure["failure_type"]
            )

    print(f"\nSaved: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
