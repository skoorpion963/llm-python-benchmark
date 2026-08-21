"""Filesystem-backed implementation that preserves opaque storage keys."""

from __future__ import annotations

import mimetypes
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import BinaryIO

from event_processor.exceptions import StorageKeyNotFound, UnsafeStorageKey
from event_processor.models import FileMetadata


class LocalStorage:
    def __init__(self, root: Path) -> None:
        self._root = root.resolve()

    def _path_for(self, key: str) -> Path:
        if not key or Path(key).is_absolute():
            raise UnsafeStorageKey(key)
        path = (self._root / key).resolve()
        if not path.is_relative_to(self._root):
            raise UnsafeStorageKey(key)
        return path

    @contextmanager
    def open_reader(self, key: str) -> Iterator[BinaryIO]:
        path = self._path_for(key)
        try:
            with path.open("rb") as reader:
                yield reader
        except FileNotFoundError as exc:
            raise StorageKeyNotFound(key) from exc

    def stat(self, key: str) -> FileMetadata:
        path = self._path_for(key)
        try:
            details = path.stat()
        except FileNotFoundError as exc:
            raise StorageKeyNotFound(key) from exc
        content_type, _ = mimetypes.guess_type(path.name)
        return FileMetadata(
            key=key,
            size=details.st_size,
            modified_at=datetime.fromtimestamp(details.st_mtime, tz=UTC),
            content_type=content_type,
        )

    def exists(self, key: str) -> bool:
        try:
            return self._path_for(key).is_file()
        except UnsafeStorageKey:
            return False

    def iter_keys(self, prefix: str = "") -> Iterator[str]:
        if not self._root.exists():
            return
        for path in sorted(item for item in self._root.rglob("*") if item.is_file()):
            key = path.relative_to(self._root).as_posix()
            if key.startswith(prefix):
                yield key

