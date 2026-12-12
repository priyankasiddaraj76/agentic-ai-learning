
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class BudgetLimits:
    max_total_tokens: int = 30_000
    max_input_tokens: int = 24_000
    max_output_tokens: int = 6_000
    max_steps: int = 20
    max_agent_calls: int = 8
    max_tool_calls: int = 6


def load_budget_limits() -> BudgetLimits:
    return BudgetLimits(
        max_total_tokens=int(
            os.getenv("P2_MAX_TOTAL_TOKENS", "30000")
        ),
        max_input_tokens=int(
            os.getenv("P2_MAX_INPUT_TOKENS", "24000")
        ),
        max_output_tokens=int(
            os.getenv("P2_MAX_OUTPUT_TOKENS", "6000")
        ),
        max_steps=int(os.getenv("P2_MAX_STEPS", "20")),
        max_agent_calls=int(
            os.getenv("P2_MAX_AGENT_CALLS", "8")
        ),
        max_tool_calls=int(
            os.getenv("P2_MAX_TOOL_CALLS", "6")
        ),
    )


def check_token_budget(
    input_tokens: int,
    output_tokens: int,
    limits: BudgetLimits,
) -> tuple[bool, str | None]:

    total_tokens = input_tokens + output_tokens

    if input_tokens > limits.max_input_tokens:
        return False, "INPUT_TOKEN_BUDGET_EXCEEDED"

    if output_tokens > limits.max_output_tokens:
        return False, "OUTPUT_TOKEN_BUDGET_EXCEEDED"

    if total_tokens > limits.max_total_tokens:
        return False, "TOTAL_TOKEN_BUDGET_EXCEEDED"

    return True, None


def check_run_limits(
    step_count: int,
    agent_call_count: int,
    tool_call_count: int,
    limits: BudgetLimits,
) -> tuple[bool, str | None]:

    if step_count > limits.max_steps:
        return False, "MAX_GRAPH_STEPS_EXCEEDED"

    if agent_call_count > limits.max_agent_calls:
        return False, "MAX_AGENT_CALLS_EXCEEDED"

    if tool_call_count > limits.max_tool_calls:
        return False, "MAX_TOOL_CALLS_EXCEEDED"

    return True, None
