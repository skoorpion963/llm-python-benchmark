from io import BytesIO

import pytest

from event_processor.services.streaming import iter_nonempty_lines


def test_strips_and_skips_empty_lines() -> None:
    assert list(iter_nonempty_lines(BytesIO(b" one \n\n two\r\n"))) == [b"one", b"two"]


def test_invalid_limit() -> None:
    with pytest.raises(ValueError):
        list(iter_nonempty_lines(BytesIO(b"x"), max_line_bytes=0))

