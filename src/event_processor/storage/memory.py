"""Deterministic in-memory storage for tests and local experiments."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from io import BytesIO
from threading import RLock
from typing import BinaryIO

from event_processor.exceptions import StorageKeyNotFound
from event_processor.models import FileMetadata


class MemoryStorage:
    def __init__(self) -> None:
        self._objects: dict[str, tuple[bytes, datetime, str | None]] = {}
        self._lock = RLock()

    def put(
        self,
        key: str,
        data: bytes,
        *,
        content_type: str | None = None,
        modified_at: datetime | None = None,
    ) -> None:
        if not key or key.startswith("/"):
            raise ValueError("key must be a non-empty relative identifier")
        timestamp = modified_at or datetime.now(UTC)
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("modified_at must be timezone-aware")
        with self._lock:
            self._objects[key] = (bytes(data), timestamp, content_type)

    @contextmanager
    def open_reader(self, key: str) -> Iterator[BinaryIO]:
        with self._lock:
            try:
                data = self._objects[key][0]
            except KeyError as exc:
                raise StorageKeyNotFound(key) from exc
        reader = BytesIO(data)
        try:
            yield reader
        finally:
            reader.close()

    def stat(self, key: str) -> FileMetadata:
        with self._lock:
            try:
                data, modified_at, content_type = self._objects[key]
            except KeyError as exc:
                raise StorageKeyNotFound(key) from exc
        return FileMetadata(key, len(data), modified_at, content_type)

    def exists(self, key: str) -> bool:
        with self._lock:
            return key in self._objects

    def iter_keys(self, prefix: str = "") -> Iterator[str]:
        with self._lock:
            keys = sorted(key for key in self._objects if key.startswith(prefix))
        yield from keys

