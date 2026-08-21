from __future__ import annotations

import asyncio

from event_processor.exceptions import DuplicateEvent
from event_processor.models import Event


class MemoryEventRepository:
    """Atomic in-memory repository with deterministic read ordering."""

    def __init__(self) -> None:
        self._events: dict[str, Event] = {}
        self._lock = asyncio.Lock()

    async def save_many(self, events: list[Event]) -> None:
        async with self._lock:
            incoming_ids = [event.event_id for event in events]
            if len(set(incoming_ids)) != len(incoming_ids):
                raise DuplicateEvent("duplicate id inside batch")
            duplicates = set(incoming_ids).intersection(self._events)
            if duplicates:
                duplicate = min(duplicates)
                raise DuplicateEvent(f"event already exists: {duplicate}")
            self._events.update((event.event_id, event) for event in events)

    async def get(self, event_id: str) -> Event | None:
        async with self._lock:
            return self._events.get(event_id)

    async def list_events(self) -> list[Event]:
        async with self._lock:
            return sorted(
                self._events.values(),
                key=lambda event: (event.timestamp, event.event_id),
            )

    async def list_by_source(self, source_key: str) -> list[Event]:
        async with self._lock:
            matches = (event for event in self._events.values() if event.source_key == source_key)
            return sorted(matches, key=lambda event: (event.timestamp, event.event_id))

    async def count(self) -> int:
        async with self._lock:
            return len(self._events)
