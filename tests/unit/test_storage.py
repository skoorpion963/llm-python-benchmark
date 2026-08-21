from datetime import UTC, datetime

import pytest

from event_processor.exceptions import StorageKeyNotFound, UnsafeStorageKey
from event_processor.storage.local import LocalStorage
from event_processor.storage.memory import MemoryStorage


def test_memory_storage_reader_is_fresh_and_closed() -> None:
    storage = MemoryStorage()
    storage.put("events/a.jsonl", b"one", modified_at=datetime(2026, 1, 1, tzinfo=UTC))
    with storage.open_reader("events/a.jsonl") as reader:
        assert reader.read() == b"one"
    assert reader.closed
    with storage.open_reader("events/a.jsonl") as second:
        assert second.tell() == 0


def test_memory_storage_lists_sorted_prefix() -> None:
    storage = MemoryStorage()
    storage.put("b/2", b"")
    storage.put("a/1", b"")
    storage.put("b/1", b"")
    assert list(storage.iter_keys("b/")) == ["b/1", "b/2"]


def test_missing_memory_key_uses_domain_exception() -> None:
    storage = MemoryStorage()
    with pytest.raises(StorageKeyNotFound):
        storage.stat("missing")


def test_local_storage_rejects_path_escape(tmp_path: pytest.TempPathFactory) -> None:
    storage = LocalStorage(tmp_path)  # type: ignore[arg-type]
    with pytest.raises(UnsafeStorageKey):
        storage.stat("../secret")

