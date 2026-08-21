from __future__ import annotations

from contextlib import contextmanager
from typing import BinaryIO, Iterator


@contextmanager
def open_decompressed(reader: BinaryIO, key: str) -> Iterator[BinaryIO]:
    yield reader

