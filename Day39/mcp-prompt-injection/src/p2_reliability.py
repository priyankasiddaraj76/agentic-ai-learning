
import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

from src.p2_budget import (
    load_budget_limits,
    check_run_limits,
)

T = TypeVar("T")


class RetryExhaustedError(Exception):
    """Raised when all retry attempts have failed."""


class OperationTimeoutError(Exception):
    """Raised when an operation exceeds its time limit."""


async def retry_async(
    operation: Callable[[], Awaitable[T]],
    *,
    max_attempts: int = 3,
    timeout_seconds: float = 30,
    initial_delay_seconds: float = 1,
) -> T:
    """
    Retry a safe asynchronous operation.

    Retryable failures:
      - ConnectionError
      - OSError
      - Operation timeout

    Delay uses exponential backoff:
      Attempt 1 -> no delay before first execution
      Attempt 2 -> 1 second
      Attempt 3 -> 2 seconds
    """

    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be greater than 0")
    if initial_delay_seconds < 0:
        raise ValueError("initial_delay_seconds must be non-negative")

    last_error: Exception | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            return await asyncio.wait_for(
                operation(),
                timeout=timeout_seconds,
            )

        except asyncio.TimeoutError as exc:
            last_error = OperationTimeoutError(
                f"Operation timed out after {timeout_seconds}s"
            )

        except (ConnectionError, OSError) as exc:
            last_error = exc

        if attempt < max_attempts:
            delay = initial_delay_seconds * (2 ** (attempt - 1))
            await asyncio.sleep(delay)

    raise RetryExhaustedError(
        f"Operation failed after {max_attempts} attempts: "
        f"{last_error}"
    ) from last_error

def enforce_run_limits(state):
    limits = load_budget_limits()

    allowed, reason = check_run_limits(
        step_count=state.get("step_count", 0),
        agent_call_count=state.get("agent_call_count", 0),
        tool_call_count=state.get("tool_call_count", 0),
        limits=limits,
    )

    if not allowed:
        return {
            "workflow_status": "ESCALATED",
            "failure_reason": reason,
            "failed_component": "reliability_guard",
        }

    return {}
