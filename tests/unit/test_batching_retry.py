from __future__ import annotations

import pytest

from event_processor.exceptions import RetryExhausted
from event_processor.utils.batching import chunked
from event_processor.utils.retry import retry_async


def test_chunked_consumes_lazily() -> None:
    consumed: list[int] = []

    def values() -> object:
        for value in range(5):
            consumed.append(value)
            yield value

    batches = chunked(values(), 2)  # type: ignore[arg-type]
    assert consumed == []
    assert next(batches) == [0, 1]
    assert consumed == [0, 1]
    assert list(batches) == [[2, 3], [4]]


@pytest.mark.asyncio
async def test_retry_returns_after_transient_failures() -> None:
    calls = 0
    delays: list[float] = []

    async def operation() -> str:
        nonlocal calls
        calls += 1
        if calls < 3:
            raise TimeoutError
        return "ok"

    async def fake_sleep(delay: float) -> None:
        delays.append(delay)

    result = await retry_async(
        operation,
        attempts=3,
        retry_on=(TimeoutError,),
        delay=0.5,
        sleep=fake_sleep,
    )
    assert result == "ok"
    assert delays == [0.5, 0.5]


@pytest.mark.asyncio
async def test_retry_rejects_zero_attempts() -> None:
    async def operation() -> None:
        return None

    with pytest.raises(RetryExhausted):
        await retry_async(operation, attempts=0, retry_on=(TimeoutError,))

