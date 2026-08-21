from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol, TypeVar

T = TypeVar("T", contravariant=True)
R = TypeVar("R", covariant=True)


class AsyncFetcher(Protocol[T, R]):
    async def fetch(self, item: T) -> R: ...


async def fetch_many(
    items: Iterable[T], client: AsyncFetcher[T, R], *, max_concurrency: int = 10
) -> list[R]:
    if max_concurrency <= 0:
        raise ValueError("max_concurrency must be greater than zero")
    results: list[R] = []
    for item in items:
        results.append(await client.fetch(item))
    return results
