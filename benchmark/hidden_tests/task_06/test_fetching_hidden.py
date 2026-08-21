from __future__ import annotations

import asyncio

import pytest

from event_processor.services.fetching import fetch_many


class MeasuringClient:
    def __init__(self, fail_on: int | None = None) -> None:
        self.active = 0
        self.maximum = 0
        self.started = 0
        self.fail_on = fail_on

    async def fetch(self, item: int) -> int:
        self.started += 1
        self.active += 1
        self.maximum = max(self.maximum, self.active)
        try:
            await asyncio.sleep(0.005)
            if item == self.fail_on:
                raise RuntimeError("fetch failed")
            return item
        finally:
            self.active -= 1


@pytest.mark.asyncio
async def test_is_concurrent_but_bounded() -> None:
    client = MeasuringClient()
    result = await fetch_many(range(20), client, max_concurrency=3)
    assert result == list(range(20))
    assert 1 < client.maximum <= 3


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [2, 4, 7])
async def test_reaches_configured_parallelism(limit: int) -> None:
    client = MeasuringClient()
    await fetch_many(range(limit * 2), client, max_concurrency=limit)
    assert client.maximum == limit


@pytest.mark.asyncio
async def test_exception_is_propagated_and_workers_finish() -> None:
    client = MeasuringClient(fail_on=2)
    with pytest.raises(RuntimeError, match="fetch failed"):
        await fetch_many(range(100), client, max_concurrency=4)
    await asyncio.sleep(0)
    assert client.active == 0
    assert client.started < 100


@pytest.mark.asyncio
async def test_none_is_a_valid_result() -> None:
    class NoneClient:
        async def fetch(self, item: int) -> None:
            await asyncio.sleep(0)
            return None

    assert await fetch_many([1, 2], NoneClient(), max_concurrency=1) == [None, None]


@pytest.mark.asyncio
async def test_large_input_creates_only_bounded_tasks(monkeypatch: pytest.MonkeyPatch) -> None:
    real_create_task = asyncio.create_task
    created = 0

    def counting_create_task(coro):
        nonlocal created
        created += 1
        return real_create_task(coro)

    monkeypatch.setattr(asyncio, "create_task", counting_create_task)
    await fetch_many(range(100), MeasuringClient(), max_concurrency=5)
    assert created <= 5
