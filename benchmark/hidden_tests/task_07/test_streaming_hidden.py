from io import BytesIO

import pytest

from event_processor.exceptions import ParseError
from event_processor.services.streaming import iter_nonempty_lines


class InstrumentedReader(BytesIO):
    def __init__(self, data: bytes) -> None:
        super().__init__(data)
        self.readline_calls = 0

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            raise AssertionError("unbounded read is forbidden")
        return super().read(size)

    def readline(self, size: int = -1) -> bytes:
        assert size > 0
        self.readline_calls += 1
        return super().readline(size)


def test_is_lazy_and_never_uses_unbounded_read() -> None:
    reader = InstrumentedReader(b"first\nsecond\nthird\n")
    lines = iter_nonempty_lines(reader, max_line_bytes=10)
    assert reader.readline_calls == 0
    assert next(lines) == b"first"
    assert reader.readline_calls == 1


def test_line_limit_is_enforced_without_overreading() -> None:
    with pytest.raises(ParseError, match="exceeds"):
        list(iter_nonempty_lines(InstrumentedReader(b"123456\n"), max_line_bytes=5))


@pytest.mark.parametrize("limit", [0, -5])
def test_nonpositive_limit(limit: int) -> None:
    with pytest.raises(ValueError):
        next(iter_nonempty_lines(InstrumentedReader(b"x"), max_line_bytes=limit))


def test_final_line_without_newline() -> None:
    assert list(iter_nonempty_lines(InstrumentedReader(b"a\nb"), max_line_bytes=2)) == [b"a", b"b"]


def test_exact_limit_allows_crlf() -> None:
    reader = InstrumentedReader(b"12345\r\n")
    assert list(iter_nonempty_lines(reader, max_line_bytes=5)) == [b"12345"]
