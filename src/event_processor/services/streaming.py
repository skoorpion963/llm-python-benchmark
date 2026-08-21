from __future__ import annotations

from collections.abc import Iterator
from typing import BinaryIO

from event_processor.exceptions import ParseError

DEFAULT_MAX_LINE_BYTES = 1024 * 1024


def iter_nonempty_lines(
    reader: BinaryIO, *, max_line_bytes: int = DEFAULT_MAX_LINE_BYTES
) -> Iterator[bytes]:
    """Read one bounded line at a time, rejecting records beyond the configured limit."""

    if max_line_bytes <= 0:
        raise ValueError("max_line_bytes must be greater than zero")
    # Two extra bytes permit an exact-size record followed by CRLF.
    while line := reader.readline(max_line_bytes + 2):
        content = line.removesuffix(b"\n").removesuffix(b"\r")
        if len(content) > max_line_bytes:
            raise ParseError(f"line exceeds {max_line_bytes} bytes")
        stripped = content.strip()
        if stripped:
            yield stripped
