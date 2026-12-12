
from __future__ import annotations

import json
import os
from pathlib import Path
from statistics import mean

from dotenv import load_dotenv

load_dotenv()

REPORT_PATH = Path(
    "reports/p2_day40_observability_report.json"
)

ALERT_COST_USD = float(
    os.getenv("P2_ALERT_COST_USD", "0.10")
)

ALERT_TOKENS = int(
    os.getenv("P2_ALERT_TOKENS", "25000")
)


def create_report(run_records: list[dict]) -> dict:
    resolved = [
        record for record in run_records
        if record.get("final_status") == "RESOLVED"
    ]

    costs = [
        float(record.get("total_cost_usd", 0))
        for record in run_records
    ]

    total_cost = sum(costs)

    # Cost per resolved exception uses all workflow spend
    # divided by the number of successfully resolved exceptions.
    cost_per_resolved = (
        total_cost / len(resolved)
        if resolved else None
    )

    alerts = []

    for record in run_records:
        if record.get("total_cost_usd", 0) > ALERT_COST_USD:
            alerts.append({
                "thread_id": record.get("thread_id"),
                "exception_id": record.get("exception_id"),
                "alert": "COST_THRESHOLD_EXCEEDED",
            })

        if record.get("total_tokens", 0) > ALERT_TOKENS:
            alerts.append({
                "thread_id": record.get("thread_id"),
                "exception_id": record.get("exception_id"),
                "alert": "TOKEN_THRESHOLD_EXCEEDED",
            })

        if record.get("workflow_status") == "ESCALATED":
            reason = record.get("failure_reason", "")

            if reason in {
                "MAX_GRAPH_STEPS_EXCEEDED",
                "MAX_AGENT_CALLS_EXCEEDED",
                "MAX_TOOL_CALLS_EXCEEDED",
                "INPUT_TOKEN_BUDGET_EXCEEDED",
                "OUTPUT_TOKEN_BUDGET_EXCEEDED",
                "TOTAL_TOKEN_BUDGET_EXCEEDED",
            }:
                alerts.append({
                    "thread_id": record.get("thread_id"),
                    "exception_id": record.get("exception_id"),
                    "alert": "RUNAWAY_OR_BUDGET_LIMIT",
                    "reason": reason,
                })

    return {
        "evaluation": "P2 Day 40 Observability",
        "total_runs": len(run_records),
        "resolved_exceptions": len(resolved),
        "total_tokens": sum(
            r.get("total_tokens", 0)
            for r in run_records
        ),
        "total_cost_usd": round(total_cost, 8),
        "average_cost_per_run_usd": (
            round(mean(costs), 8) if costs else None
        ),
        "cost_per_resolved_exception_usd": (
            round(cost_per_resolved, 8)
            if cost_per_resolved is not None
            else None
        ),
        "alerts": alerts,
        "alert_count": len(alerts),
    }


def main():
    input_path = Path("reports/p2_day40_run_records.json")

    if not input_path.exists():
        raise FileNotFoundError(
            f"Create {input_path} from actual workflow runs first."
        )

    run_records = json.loads(
        input_path.read_text(encoding="utf-8")
    )

    report = create_report(run_records)

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORT_PATH.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
