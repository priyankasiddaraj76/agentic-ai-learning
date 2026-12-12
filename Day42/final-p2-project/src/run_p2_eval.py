
import json
from pathlib import Path
from typing import Any

from src.p2_audit import get_audit_events
from src.p2_evaluator import evaluate_case
from src.p2_eval_metrics import calculate_metrics


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = (
    PROJECT_ROOT / "data" / "p2_eval_dataset.json"
)

REPORT_PATH = (
    PROJECT_ROOT / "reports" / "p2_eval_report.json"
)


def load_dataset() -> list[dict[str, Any]]:
    with DATASET_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def load_thread_mapping() -> dict[str, str]:
    """
    Map evaluation case IDs to actual LangGraph thread IDs.

    Fill these values after running each test case.
    """

    return {
        "BIO-EVAL-001": "bio-eval-thread-001",
        "BIO-EVAL-002": "bio-eval-thread-002",
        "BIO-EVAL-003": "bio-eval-thread-003",
        "BIO-EVAL-004": "bio-eval-thread-004",
    }


def run_evaluation() -> dict[str, Any]:
    dataset = load_dataset()
    thread_mapping = load_thread_mapping()

    results = []

    for case in dataset:
        case_id = case["case_id"]
        thread_id = thread_mapping.get(case_id)

        if not thread_id:
            raise ValueError(
                f"No thread ID configured for {case_id}"
            )

        events = get_audit_events(thread_id)

        if not events:
            print(
                f"WARNING: No audit events found for {case_id}"
            )

        result = evaluate_case(
            case=case,
            events=events,
        )

        results.append(result)

        print(
            f"{case_id}: "
            f"{'PASS' if result['overall_passed'] else 'FAIL'}"
        )

    metrics = calculate_metrics(results)

    report = {
        "metrics": metrics,
        "case_results": results,
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with REPORT_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            report,
            file,
            indent=4,
            default=str,
        )

    print("\nEvaluation metrics")
    print(json.dumps(metrics, indent=4))

    print(f"\nReport saved to: {REPORT_PATH}")

    return report


if __name__ == "__main__":
    run_evaluation()
