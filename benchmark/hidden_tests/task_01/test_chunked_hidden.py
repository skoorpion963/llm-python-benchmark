from itertools import count, islice

import pytest

from event_processor.utils.batching import chunked


def test_is_lazy_and_accepts_one_shot_iterators() -> None:
    consumed: list[int] = []

    def source():
        for value in range(6):
            consumed.append(value)
            yield value

    batches = chunked(source(), 3)
    assert consumed == []
    assert next(batches) == [0, 1, 2]
    assert consumed == [0, 1, 2]


def test_infinite_iterator() -> None:
    assert list(islice(chunked(count(), 2), 3)) == [[0, 1], [2, 3], [4, 5]]


def test_empty_input() -> None:
    assert list(chunked(iter(()), 4)) == []


@pytest.mark.parametrize("size", [0, -1, -100])
def test_all_nonpositive_sizes_fail(size: int) -> None:
    with pytest.raises(ValueError):
        next(chunked(count(), size))

