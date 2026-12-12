
from src.p2_cost_tracker import ModelUsage, RunCost


def test_token_total():
    usage = ModelUsage(
        model="gemini-test",
        input_tokens=1000,
        output_tokens=500,
        input_price_per_million=1.0,
        output_price_per_million=2.0,
    )

    assert usage.total_tokens == 1500


def test_cost_calculation():
    usage = ModelUsage(
        model="gemini-test",
        input_tokens=1_000_000,
        output_tokens=1_000_000,
        input_price_per_million=1.0,
        output_price_per_million=2.0,
    )

    assert usage.total_cost == 3.0


def test_run_cost_aggregation():
    run = RunCost(
        thread_id="thread-1",
        exception_id="105",
    )

    run.add_usage(
        ModelUsage(
            "gemini-test", 1000, 500, 1.0, 2.0
        )
    )

    run.add_usage(
        ModelUsage(
            "gemini-test", 2000, 300, 1.0, 2.0
        )
    )

    report = run.report()

    assert report["total_input_tokens"] == 3000
    assert report["total_output_tokens"] == 800
    assert report["total_tokens"] == 3800
    assert report["model_calls"] == 2
