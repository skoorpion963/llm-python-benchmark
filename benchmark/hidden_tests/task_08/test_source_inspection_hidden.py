from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime
from io import BytesIO

import pytest

from event_processor.models import FileMetadata
from event_processor.services.source_inspection import SourceDescription, describe_source


class StrictStorage:
    def __init__(self, *, exists: bool = True, fail_read: bool = False) -> None:
        self.present = exists
        self.fail_read = fail_read
        self.calls: list[str] = []
        self.reader: BytesIO | None = None

    def exists(self, key: str) -> bool:
        self.calls.append(f"exists:{key}")
        return self.present

    def stat(self, key: str) -> FileMetadata:
        self.calls.append(f"stat:{key}")
        return FileMetadata(key, 99, datetime(2026, 1, 1, tzinfo=UTC), "synthetic/type")

    @contextmanager
    def open_reader(self, key: str):
        self.calls.append(f"open:{key}")
        self.reader = BytesIO(b"abcdefghijklmnop-more")
        try:
            if self.fail_read:
                raise OSError("reader failure")
            yield self.reader
        finally:
            self.reader.close()

    def iter_keys(self, prefix: str = ""):
        raise AssertionError("iter_keys is not needed")


def test_uses_only_contract_methods_in_order() -> None:
    storage = StrictStorage()
    assert describe_source(storage, "opaque/key") == SourceDescription(
        "opaque/key", 99, "synthetic/type", b"abcdefghijklmnop"
    )
    assert storage.calls == ["exists:opaque/key", "stat:opaque/key", "open:opaque/key"]
    assert storage.reader is not None and storage.reader.closed


def test_missing_does_not_stat_or_open() -> None:
    storage = StrictStorage(exists=False)
    assert describe_source(storage, "missing") is None
    assert storage.calls == ["exists:missing"]


def test_reader_error_propagates_and_closes() -> None:
    storage = StrictStorage(fail_read=True)
    with pytest.raises(OSError, match="reader failure"):
        describe_source(storage, "key")
    assert storage.reader is not None and storage.reader.closed

