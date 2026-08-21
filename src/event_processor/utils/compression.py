from __future__ import annotations

import gzip
from collections.abc import Iterator
from contextlib import contextmanager
from typing import BinaryIO, cast


@contextmanager
def open_decompressed(reader: BinaryIO, key: str) -> Iterator[BinaryIO]:
    """Expose gzip and plain readers through the same context-managed interface."""

    if key.casefold().endswith(".gz"):
        compressed = cast(BinaryIO, gzip.GzipFile(fileobj=reader, mode="rb"))
        try:
            yield compressed
        finally:
            compressed.close()
    else:
        yield reader
