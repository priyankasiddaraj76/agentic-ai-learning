
from src.p2_budget import (
    BudgetLimits,
    check_token_budget,
    check_run_limits,
)


def test_token_budget_passes():
    limits = BudgetLimits()

    allowed, reason = check_token_budget(
        1000, 500, limits
    )

    assert allowed is True
    assert reason is None


def test_total_token_budget_exceeded():
    limits = BudgetLimits(max_total_tokens=1000)

    allowed, reason = check_token_budget(
        800, 500, limits
    )

    assert allowed is False
    assert reason == "TOTAL_TOKEN_BUDGET_EXCEEDED"


def test_step_limit_exceeded():
    limits = BudgetLimits(max_steps=10)

    allowed, reason = check_run_limits(
        step_count=11,
        agent_call_count=2,
        tool_call_count=1,
        limits=limits,
    )

    assert allowed is False
    assert reason == "MAX_GRAPH_STEPS_EXCEEDED"


def test_agent_call_limit_exceeded():
    limits = BudgetLimits(max_agent_calls=3)

    allowed, reason = check_run_limits(
        step_count=5,
        agent_call_count=4,
        tool_call_count=1,
        limits=limits,
    )

    assert allowed is False
    assert reason == "MAX_AGENT_CALLS_EXCEEDED"


def test_tool_call_limit_exceeded():
    limits = BudgetLimits(max_tool_calls=2)

    allowed, reason = check_run_limits(
        step_count=5,
        agent_call_count=2,
        tool_call_count=3,
        limits=limits,
    )

    assert allowed is False
    assert reason == "MAX_TOOL_CALLS_EXCEEDED"
