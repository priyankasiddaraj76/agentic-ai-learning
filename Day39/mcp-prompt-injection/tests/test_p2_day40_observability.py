
from src.run_p2_day40_report import create_report


def test_cost_per_resolved_exception():
    records = [
        {
            "thread_id": "t1",
            "exception_id": "105",
            "final_status": "RESOLVED",
            "total_tokens": 1000,
            "total_cost_usd": 0.02,
        },
        {
            "thread_id": "t2",
            "exception_id": "106",
            "final_status": "ESCALATED",
            "total_tokens": 500,
            "total_cost_usd": 0.01,
        },
    ]

    report = create_report(records)

    assert report["resolved_exceptions"] == 1
    assert report["total_cost_usd"] == 0.03
    assert report["cost_per_resolved_exception_usd"] == 0.03


def test_alert_for_high_token_usage():
    records = [
        {
            "thread_id": "t1",
            "exception_id": "105",
            "final_status": "RESOLVED",
            "workflow_status": "COMPLETED",
            "total_tokens": 30000,
            "total_cost_usd": 0.01,
        }
    ]

    report = create_report(records)

    assert report["alert_count"] >= 1
    assert any(
        a["alert"] == "TOKEN_THRESHOLD_EXCEEDED"
        for a in report["alerts"]
    )


def test_no_resolved_exceptions():
    records = [
        {
            "thread_id": "t1",
            "exception_id": "105",
            "final_status": "ESCALATED",
            "total_tokens": 1000,
            "total_cost_usd": 0.01,
        }
    ]

    report = create_report(records)

    assert report["resolved_exceptions"] == 0
    assert report["cost_per_resolved_exception_usd"] is None
