from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from event_processor.models import Event, EventType, FileFormat
from event_processor.parsers.csv_parser import CsvEventParser
from event_processor.parsers.jsonl_parser import JsonlEventParser
from event_processor.parsers.registry import ParserRegistry
from event_processor.repositories.memory import MemoryEventRepository
from event_processor.services.processing import ProcessingService
from event_processor.services.statistics import calculate_statistics
from event_processor.storage.memory import MemoryStorage
from event_processor.transformers.event_transformer import EventTransformer
from event_processor.validation.validator import EventValidator


def make(event_id: str, minutes: int, source: str | None) -> Event:
    return Event(
        event_id,
        "u",
        EventType.PAGE_VIEW,
        datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=minutes),
        {"path": "/"},
        source,
    )


def test_old_positional_construction_and_existing_source_are_preserved() -> None:
    old_client = Event("old", "u", EventType.LOGIN, datetime.now(UTC), {"x": 1})
    assert old_client.source_key is None
    sourced = make("new", 0, "original")
    assert EventTransformer().transform(sourced).source_key == "original"


@pytest.mark.asyncio
async def test_repository_filter_is_sorted_and_isolated() -> None:
    repository = MemoryEventRepository()
    await repository.save_many([make("late", 2, "a"), make("other", 0, "b"), make("early", 0, "a")])
    assert [event.event_id for event in await repository.list_by_source("a")] == ["early", "late"]
    assert await repository.list_by_source("missing") == []


def test_statistics_counts_only_known_sources() -> None:
    result = calculate_statistics([make("a", 0, "one"), make("b", 1, None), make("c", 2, "one")])
    assert result.event_count_by_source == {"one": 2}


@pytest.mark.asyncio
async def test_processing_attaches_exact_opaque_storage_key() -> None:
    storage = MemoryStorage()
    key = "tenant-A/Events.JSONL"
    storage.put(
        key,
        b'{"event_id":"e","user_id":"u","event_type":"login",'
        b'"timestamp":"2026-01-01T00:00:00Z"}\n',
    )
    repository = MemoryEventRepository()
    service = ProcessingService(
        storage,
        ParserRegistry({FileFormat.CSV: CsvEventParser(), FileFormat.JSONL: JsonlEventParser()}),
        EventValidator(),
        EventTransformer(),
        repository,
    )
    await service.process(key)
    stored = await repository.get("e")
    assert stored is not None and stored.source_key == key

