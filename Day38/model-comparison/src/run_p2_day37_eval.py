
import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

from src.p2_audit import get_audit_events
from src.p2_evaluator import evaluate_case
from src.p2_eval_metrics import calculate_metrics


ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = ROOT / "data" / "p2_day37_scenarios.json"
MAPPING_PATH = ROOT / "data" / "p2_day37_run_mapping.json"
REPORT_PATH = ROOT / "reports" / "p2_day37_eval_report.json"


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, default=str)


def validate_mapping(scenarios, mapping):
    errors = []

    expected_ids = {
        scenario["scenario_id"]
        for scenario in scenarios
    }

    for scenario_id in expected_ids:
        thread_id = mapping.get(scenario_id)

        if not thread_id:
            errors.append(
                f"{scenario_id}: missing thread_id"
            )

    unknown_ids = set(mapping) - expected_ids

    for scenario_id in unknown_ids:
        errors.append(
            f"{scenario_id}: not present in the dataset"
        )

    return errors


def evaluate_scenarios(scenarios, mapping):
    results = []

    for index, scenario in enumerate(scenarios, start=1):
        scenario_id = scenario["scenario_id"]
        thread_id = mapping[scenario_id]

        print(
            f"[{index}/{len(scenarios)}] "
            f"Evaluating {scenario_id}"
        )

        try:
            events = get_audit_events(thread_id)

            if not events:
                results.append({
                    "scenario_id": scenario_id,
                    "thread_id": thread_id,
                    "evaluation_status": "MISSING_AUDIT_EVENTS",
                    "passed": False,
                    "error": "No audit events found."
                })
                continue

            # Reuse the Day 36 evaluator.
            result = evaluate_case(scenario, events)

            result["scenario_id"] = scenario_id
            result["thread_id"] = thread_id
            result["evaluation_status"] = "EVALUATED"
            result["passed"] = result["overall_passed"]

            results.append(result)

        except Exception as exc:
            results.append({
                "scenario_id": scenario_id,
                "thread_id": thread_id,
                "evaluation_status": "EVALUATION_ERROR",
                "passed": False,
                "error": str(exc)
            })

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate Day37 scenarios from recorded audit events."
    )
    parser.add_argument(
        "--mapping",
        default=str(MAPPING_PATH),
        help="Scenario-to-thread mapping JSON file.",
    )
    parser.add_argument(
        "--report",
        default=str(REPORT_PATH),
        help="Output evaluation report JSON file.",
    )
    args = parser.parse_args()

    mapping_path = Path(args.mapping)
    if not mapping_path.is_absolute():
        mapping_path = ROOT / mapping_path

    report_path = Path(args.report)
    if not report_path.is_absolute():
        report_path = ROOT / report_path

    dataset = load_json(DATASET_PATH)
    mapping = load_json(mapping_path)

    scenarios = dataset["scenarios"]

    print("=" * 60)
    print("P2 DAY 37 - AGENT EVALUATION")
    print("=" * 60)

    print(f"Total scenarios: {len(scenarios)}")

    mapping_errors = validate_mapping(scenarios, mapping)

    if mapping_errors:
        print("\nCannot start evaluation:")
        for error in mapping_errors:
            print(f" - {error}")

        print(
            "\nRun the scenarios and populate "
            "p2_day37_run_mapping.json first."
        )
        return

    results = evaluate_scenarios(scenarios, mapping)

    evaluated = [
        result for result in results
        if result["evaluation_status"] == "EVALUATED"
    ]

    # Calculate metrics using the existing Day 36 metrics module.
    metrics = calculate_metrics(evaluated)

    passed = sum(
        1 for result in results
        if result.get("passed") is True
    )

    failed = len(results) - passed

    category_summary = {}

    for category in (
        "easy",
        "ambiguous",
        "adversarial",
        "missing_data"
    ):
        category_ids = {
            scenario["scenario_id"]
            for scenario in scenarios
            if scenario["category"] == category
        }

        category_results = [
            result for result in results
            if result["scenario_id"] in category_ids
        ]

        category_passed = sum(
            1 for result in category_results
            if result.get("passed") is True
        )

        category_summary[category] = {
            "total": len(category_results),
            "passed": category_passed,
            "failed": len(category_results) - category_passed
        }

    report = {
        "dataset_name": dataset["dataset_name"],
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_scenarios": len(scenarios),
        "evaluated_scenarios": len(evaluated),
        "passed": passed,
        "failed": failed,
        "pass_rate_percent": round(
            passed / len(results) * 100, 2
        ) if results else 0,
        "category_summary": category_summary,
        "metrics": metrics,
        "scenario_results": results
    }

    save_json(report_path, report)

    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)

    print(f"Total scenarios : {len(scenarios)}")
    print(f"Evaluated       : {len(evaluated)}")
    print(f"Passed          : {passed}")
    print(f"Failed          : {failed}")
    print(f"Pass rate       : {report['pass_rate_percent']}%")

    print("\nCategory results:")

    for category, summary in category_summary.items():
        print(
            f"{category:15} "
            f"{summary['passed']}/{summary['total']} passed"
        )

    print(f"\nReport saved to: {report_path}")


if __name__ == "__main__":
    main()
