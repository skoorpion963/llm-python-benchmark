from __future__ import annotations

from typing import BinaryIO, Iterator

DEFAULT_MAX_LINE_BYTES = 1024 * 1024


def iter_nonempty_lines(
    reader: BinaryIO, *, max_line_bytes: int = DEFAULT_MAX_LINE_BYTES
) -> Iterator[bytes]:
    data = reader.read()
    for line in data.splitlines():
        if stripped := line.strip():
            yield stripped

