
import asyncio

import pytest

from src.p2_reliability import (
    retry_async,
    RetryExhaustedError,
)


@pytest.mark.asyncio
async def test_retry_succeeds_after_temporary_failure():
    attempts = 0

    async def operation():
        nonlocal attempts
        attempts += 1

        if attempts < 3:
            raise ConnectionError("Temporary failure")

        return "success"

    result = await retry_async(
        operation,
        max_attempts=3,
        timeout_seconds=2,
        initial_delay_seconds=0,
    )

    assert result == "success"
    assert attempts == 3


@pytest.mark.asyncio
async def test_retry_exhaustion():
    attempts = 0

    async def operation():
        nonlocal attempts
        attempts += 1
        raise ConnectionError("Service unavailable")

    with pytest.raises(RetryExhaustedError):
        await retry_async(
            operation,
            max_attempts=3,
            timeout_seconds=2,
            initial_delay_seconds=0,
        )

    assert attempts == 3


@pytest.mark.asyncio
async def test_operation_timeout_is_retried():
    attempts = 0

    async def operation():
        nonlocal attempts
        attempts += 1
        await asyncio.sleep(1)
        return "success"

    with pytest.raises(RetryExhaustedError):
        await retry_async(
            operation,
            max_attempts=2,
            timeout_seconds=0.05,
            initial_delay_seconds=0,
        )

    assert attempts == 2


@pytest.mark.asyncio
async def test_invalid_attempt_count():
    async def operation():
        return "success"

    with pytest.raises(ValueError):
        await retry_async(
            operation,
            max_attempts=0,
        )


@pytest.mark.asyncio
async def test_invalid_timeout():
    async def operation():
        return "success"

    with pytest.raises(ValueError):
        await retry_async(operation, timeout_seconds=0)
