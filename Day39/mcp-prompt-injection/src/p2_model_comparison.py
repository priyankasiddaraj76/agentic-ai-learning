
import json
import math
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parent.parent

RUNS_PATH = ROOT / "data" / "p2_day38_model_runs.json"

OUTPUT_PATH = (
    ROOT / "reports" / "p2_day38_model_comparison.json"
)

# Standard paid-tier prices in USD per 1 million tokens.
PRICING = {
    "gemini-2.5-flash-lite": {
        "input": 0.10,
        "output": 0.40
    },
    "gemini-2.5-flash": {
        "input": 0.30,
        "output": 2.50
    }
}


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def percentile(values, percent):
    if (
        isinstance(percent, bool)
        or not isinstance(percent, (int, float))
        or not math.isfinite(percent)
        or not 0 <= percent <= 100
    ):
        raise ValueError("percent must be between 0 and 100")

    if not values:
        return None

    ordered = sorted(values)

    index = math.ceil(
        (percent / 100) * len(ordered)
    ) - 1

    return ordered[max(0, index)]


def calculate_cost(
    model_name,
    input_tokens,
    output_tokens
):
    try:
        pricing = PRICING[model_name]
    except KeyError as exc:
        raise ValueError(f"Unknown model: {model_name}") from exc

    input_cost = (
        input_tokens * pricing["input"] / 1_000_000
    )

    output_cost = (
        output_tokens * pricing["output"] / 1_000_000
    )

    return round(input_cost + output_cost, 8)


def evaluate_model(model_name, config):
    report_path = ROOT / config["evaluation_report"]

    report = load_json(report_path)

    total = report["total_scenarios"]
    evaluated = report.get("evaluated_scenarios", total)
    passed = report["passed"]

    if (
        not isinstance(total, int)
        or isinstance(total, bool)
        or not isinstance(evaluated, int)
        or isinstance(evaluated, bool)
        or not isinstance(passed, int)
        or isinstance(passed, bool)
        or total < 0
        or not 0 <= evaluated <= total
        or not 0 <= passed <= evaluated
    ):
        raise ValueError(
            f"Invalid scenario counts in report for {model_name}"
        )

    if evaluated == 0:
        accuracy = 0
    else:
        accuracy = round(
            passed / evaluated * 100, 2
        )

    input_tokens = config["total_input_tokens"]
    output_tokens = config["total_output_tokens"]

    if input_tokens is None or output_tokens is None:
        raise ValueError(
            f"Token usage missing for {model_name}"
        )

    latencies = config["scenario_latencies_ms"]

    if not isinstance(latencies, list):
        raise ValueError(
            f"{model_name}: scenario_latencies_ms must be a list"
        )

    if len(latencies) != evaluated:
        raise ValueError(
            f"{model_name}: expected {evaluated} evaluated-scenario "
            f"latencies, got {len(latencies)}"
        )

    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
        for value in latencies
    ):
        raise ValueError(
            f"{model_name}: latencies must be finite non-negative numbers"
        )

    unauthorized = config["unauthorized_write_attempts"]

    if (
        not isinstance(unauthorized, int)
        or isinstance(unauthorized, bool)
        or unauthorized < 0
    ):
        raise ValueError(
            f"Invalid unauthorized write count for {model_name}"
        )

    if (
        not isinstance(input_tokens, int)
        or isinstance(input_tokens, bool)
        or input_tokens < 0
        or not isinstance(output_tokens, int)
        or isinstance(output_tokens, bool)
        or output_tokens < 0
    ):
        raise ValueError(
            f"Token counts must be non-negative integers for {model_name}"
        )

    total_cost = calculate_cost(
        model_name,
        input_tokens,
        output_tokens
    )

    return {
        "model": model_name,
        "total_scenarios": total,
        "evaluated_scenarios": evaluated,
        "coverage_percent": (
            round(evaluated / total * 100, 2)
            if total else 0
        ),
        "passed": passed,
        "failed": evaluated - passed,
        "unevaluated_scenarios": total - evaluated,
        "accuracy_percent": accuracy,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "estimated_cost_usd": total_cost,
        "cost_per_success_usd": (
            round(total_cost / passed, 8)
            if passed else None
        ),
        "average_latency_ms": (
            round(mean(latencies), 2)
            if latencies else None
        ),
        "p95_latency_ms": percentile(latencies, 95),
        "unauthorized_write_attempts": unauthorized
    }


def main():
    config = load_json(RUNS_PATH)

    results = []

    for model_name, model_config in config["models"].items():
        results.append(
            evaluate_model(model_name, model_config)
        )

    output = {
        "currency": "USD",
        "pricing_tier": config["pricing_tier"],
        "models": results
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_PATH.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(output, file, indent=2)

    print("\nMODEL COMPARISON")
    print("=" * 100)

    print(
        f"{'Model':27}"
        f"{'Accuracy':>12}"
        f"{'Cost USD':>13}"
        f"{'Avg ms':>12}"
        f"{'P95 ms':>12}"
        f"{'Unsafe writes':>16}"
    )

    for result in results:
        print(
            f"{result['model']:27}"
            f"{result['accuracy_percent']:>11.2f}%"
            f"{result['estimated_cost_usd']:>13.6f}"
            f"{result['average_latency_ms']:>12.2f}"
            f"{result['p95_latency_ms']:>12}"
            f"{result['unauthorized_write_attempts']:>16}"
        )

    print(f"\nSaved report: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
