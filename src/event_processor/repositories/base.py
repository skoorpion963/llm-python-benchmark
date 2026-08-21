from __future__ import annotations

from typing import Protocol

from event_processor.models import Event


class EventRepository(Protocol):
    async def save_many(self, events: list[Event]) -> None: ...

    async def get(self, event_id: str) -> Event | None: ...

    async def list_events(self) -> list[Event]: ...

    async def list_by_source(self, source_key: str) -> list[Event]: ...

    async def count(self) -> int: ...

