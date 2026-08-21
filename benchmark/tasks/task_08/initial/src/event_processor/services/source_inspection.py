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
    raise NotImplementedError

