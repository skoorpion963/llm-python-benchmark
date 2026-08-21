from __future__ import annotations

import asyncio
from collections.abc import Iterable
from typing import Protocol, TypeVar, cast

T = TypeVar("T", contravariant=True)
R = TypeVar("R", covariant=True)


class AsyncFetcher(Protocol[T, R]):
    async def fetch(self, item: T) -> R: ...


async def fetch_many(
    items: Iterable[T], client: AsyncFetcher[T, R], *, max_concurrency: int = 10
) -> list[R]:
    """Fetch in input order with a fixed number of short-lived workers."""

    if max_concurrency <= 0:
        raise ValueError("max_concurrency must be greater than zero")
    indexed = list(enumerate(items))
    if not indexed:
        return []

    queue: asyncio.Queue[tuple[int, T]] = asyncio.Queue()
    for pair in indexed:
        queue.put_nowait(pair)
    missing = object()
    results: list[R | object] = [missing] * len(indexed)

    async def worker() -> None:
        while True:
            try:
                index, item = queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            results[index] = await client.fetch(item)

    worker_count = min(max_concurrency, len(indexed))
    tasks = [asyncio.create_task(worker()) for _ in range(worker_count)]
    try:
        await asyncio.gather(*tasks)
    except BaseException:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
    if any(result is missing for result in results):
        raise AssertionError("a fetch worker exited without storing every result")
    return [cast(R, result) for result in results]
