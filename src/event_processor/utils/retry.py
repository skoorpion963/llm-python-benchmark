from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

from event_processor.exceptions import RetryExhausted

T = TypeVar("T")


async def retry_async(
    operation: Callable[[], Awaitable[T]],
    *,
    attempts: int,
    retry_on: tuple[type[Exception], ...],
    delay: float = 0.0,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> T:
    """Retry an async operation and re-raise the last eligible exception."""

    if attempts <= 0:
        raise RetryExhausted("attempts must be greater than zero")
    if delay < 0:
        raise ValueError("delay must not be negative")

    for attempt_number in range(1, attempts + 1):
        try:
            return await operation()
        except retry_on:
            if attempt_number == attempts:
                raise
            await sleep(delay)
    raise AssertionError("retry loop completed without returning or raising")

