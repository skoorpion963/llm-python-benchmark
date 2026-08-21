"""Immutable domain models shared by the application layers."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from types import MappingProxyType


class EventType(StrEnum):
    LOGIN = "login"
    LOGOUT = "logout"
    PAGE_VIEW = "page_view"
    PURCHASE = "purchase"
    ERROR = "error"


class FileFormat(StrEnum):
    CSV = "csv"
    JSONL = "jsonl"


@dataclass(frozen=True, slots=True)
class Event:
    event_id: str
    user_id: str
    event_type: EventType
    timestamp: datetime
    properties: Mapping[str, object] = field(default_factory=dict)
    source_key: str | None = None

    def __post_init__(self) -> None:
        # A defensive shallow copy prevents callers from mutating a frozen event indirectly.
        object.__setattr__(self, "properties", MappingProxyType(dict(self.properties)))


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    code: str
    message: str
    event_id: str | None = None


@dataclass(frozen=True, slots=True)
class FileMetadata:
    key: str
    size: int
    modified_at: datetime
    content_type: str | None = None

    def __post_init__(self) -> None:
        if self.size < 0:
            raise ValueError("size must not be negative")
        if self.modified_at.tzinfo is None or self.modified_at.utcoffset() is None:
            raise ValueError("modified_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class ProcessingResult:
    key: str
    parsed: int
    stored: int
    rejected: int
    issues: tuple[ValidationIssue, ...] = ()

    def __post_init__(self) -> None:
        if min(self.parsed, self.stored, self.rejected) < 0:
            raise ValueError("processing counts must not be negative")
        if self.stored + self.rejected != self.parsed:
            raise ValueError("stored and rejected counts must add up to parsed")


@dataclass(frozen=True, slots=True)
class UserSession:
    user_id: str
    started_at: datetime
    ended_at: datetime
    events: tuple[Event, ...]

    @property
    def duration(self) -> timedelta:
        return self.ended_at - self.started_at


@dataclass(frozen=True, slots=True)
class Statistics:
    total_events: int
    unique_users: int
    event_count_by_type: Mapping[EventType, int]
    event_count_by_source: Mapping[str, int]
    first_event_at: datetime | None
    last_event_at: datetime | None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "event_count_by_type",
            MappingProxyType(dict(self.event_count_by_type)),
        )
        object.__setattr__(
            self,
            "event_count_by_source",
            MappingProxyType(dict(self.event_count_by_source)),
        )

