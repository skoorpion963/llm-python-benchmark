import asyncio

import pytest

from event_processor.services.fetching import fetch_many


class Client:
    async def fetch(self, item: int) -> int:
        await asyncio.sleep(0)
        return item * 2


@pytest.mark.asyncio
async def test_returns_results_in_order() -> None:
    assert await fetch_many([3, 1, 2], Client(), max_concurrency=2) == [6, 2, 4]


@pytest.mark.asyncio
async def test_rejects_invalid_limit() -> None:
    with pytest.raises(ValueError):
        await fetch_many([1], Client(), max_concurrency=0)

