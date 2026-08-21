from __future__ import annotations

from collections.abc import Iterable, Iterator
from itertools import islice
from typing import TypeVar

T = TypeVar("T")


def chunked(iterable: Iterable[T], batch_size: int) -> Iterator[list[T]]:
    """Yield bounded lists from any iterable without materializing the input."""

    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")
    iterator = iter(iterable)
    while batch := list(islice(iterator, batch_size)):
        yield batch

