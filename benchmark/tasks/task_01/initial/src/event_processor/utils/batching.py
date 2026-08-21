from __future__ import annotations

from collections.abc import Iterable, Iterator
from typing import TypeVar

T = TypeVar("T")


def chunked(iterable: Iterable[T], batch_size: int) -> Iterator[list[T]]:
    raise NotImplementedError

