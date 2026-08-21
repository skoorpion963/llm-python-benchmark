"""The intentionally small, benchmark-specific storage interface."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import AbstractContextManager
from typing import BinaryIO, Protocol

from event_processor.models import FileMetadata


class Storage(Protocol):
    def open_reader(self, key: str) -> AbstractContextManager[BinaryIO]: ...

    def stat(self, key: str) -> FileMetadata: ...

    def exists(self, key: str) -> bool: ...

    def iter_keys(self, prefix: str = "") -> Iterator[str]: ...

