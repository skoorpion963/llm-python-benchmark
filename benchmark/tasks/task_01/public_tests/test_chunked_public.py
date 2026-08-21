import pytest

from event_processor.utils.batching import chunked


def test_regular_and_partial_batches() -> None:
    assert list(chunked([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]


def test_invalid_batch_size() -> None:
    with pytest.raises(ValueError):
        list(chunked([1], 0))

