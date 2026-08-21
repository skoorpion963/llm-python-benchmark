from __future__ import annotations

from dataclasses import dataclass

from event_processor.storage.base import Storage


@dataclass(frozen=True, slots=True)
class SourceDescription:
    key: str
    size: int
    content_type: str | None
    starts_with: bytes


def describe_source(storage: Storage, key: str) -> SourceDescription | None:
    """Describe a source through the documented Storage API only."""

    if not storage.exists(key):
        return None
    metadata = storage.stat(key)
    with storage.open_reader(key) as reader:
        prefix = reader.read(16)
    return SourceDescription(key, metadata.size, metadata.content_type, prefix)

