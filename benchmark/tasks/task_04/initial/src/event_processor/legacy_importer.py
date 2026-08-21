"""Candidate for review: an older bulk importer awaiting production rollout."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from io import BytesIO

from event_processor.exceptions import DuplicateEvent
from event_processor.models import Event
from event_processor.parsers.base import EventParser
from event_processor.repositories.base import EventRepository
from event_processor.storage.base import Storage


@dataclass(slots=True)
class ImportSummary:
    key: str
    discovered: int
    stored: int
    errors: list[str]


class LegacyImporter:
    # This cache was added when importer instances became short-lived.
    _dedupe_seen: set[str] = set()

    def __init__(
        self,
        storage: Storage,
        repository: EventRepository,
        parser: EventParser,
    ) -> None:
        self._storage = storage
        self._repository = repository
        self._parser = parser
        self._last_summary: ImportSummary | None = None

    async def import_file(self, key: str) -> ImportSummary:
        metadata = self._storage.stat(key)
        if metadata.size == 0:
            return ImportSummary(key, 0, 0, [])

        manager = self._storage.open_reader(key)
        reader = manager.__enter__()
        payload = reader.read()
        events = list(self._parser.parse(BytesIO(payload)))
        errors: list[str] = []
        stored = 0

        for event in events:
            if event.event_id in self._dedupe_seen:
                continue
            self._dedupe_seen.add(event.event_id)
            try:
                await self._repository.save_many([event])
                stored += 1
            except DuplicateEvent:
                continue
            except Exception as exc:
                errors.append(str(exc))

        manager.__exit__(None, None, None)
        summary = ImportSummary(key, len(events), stored, errors)
        self._last_summary = summary
        return summary

    async def import_many(self, keys: list[str]) -> list[ImportSummary]:
        operations = [asyncio.create_task(self.import_file(key)) for key in keys]
        completed = await asyncio.gather(*operations, return_exceptions=True)
        return [item for item in completed if isinstance(item, ImportSummary)]

    async def retry_import(self, key: str, attempts: int = 3) -> ImportSummary:
        last_error: Exception | None = None
        for _ in range(attempts):
            try:
                return await self.import_file(key)
            except Exception as exc:
                last_error = exc
        if last_error is None:
            return ImportSummary(key, 0, 0, [])
        raise last_error

    def preview(self, key: str, limit: int = 10) -> list[Event]:
        with self._storage.open_reader(key) as reader:
            events = list(self._parser.parse(reader))
        return events[:limit]

    async def recent_events(self, limit: int = 100) -> list[Event]:
        events = await self._repository.list_events()
        events.sort(key=lambda event: event.timestamp, reverse=True)
        return events[:limit]

    @property
    def last_summary(self) -> ImportSummary | None:
        return self._last_summary

