from __future__ import annotations

import gzip

import pytest

from event_processor.models import FileFormat
from event_processor.parsers.csv_parser import CsvEventParser
from event_processor.parsers.jsonl_parser import JsonlEventParser
from event_processor.parsers.registry import ParserRegistry
from event_processor.repositories.memory import MemoryEventRepository
from event_processor.services.processing import ProcessingService
from event_processor.storage.memory import MemoryStorage
from event_processor.transformers.event_transformer import EventTransformer
from event_processor.validation.validator import EventValidator


def make_service(
    storage: MemoryStorage, repository: MemoryEventRepository, *, batch_size: int = 2
) -> ProcessingService:
    parsers = ParserRegistry(
        {FileFormat.CSV: CsvEventParser(), FileFormat.JSONL: JsonlEventParser()}
    )
    return ProcessingService(
        storage,
        parsers,
        EventValidator(),
        EventTransformer(),
        repository,
        batch_size=batch_size,
    )


@pytest.mark.asyncio
async def test_processing_streams_valid_and_invalid_events() -> None:
    storage = MemoryStorage()
    repository = MemoryEventRepository()
    content = (
        b'{"event_id":"e1","user_id":"u1","event_type":"login",'
        b'"timestamp":"2026-01-01T10:00:00+03:00"}\n'
        b'{"event_id":"e2","user_id":"u1","event_type":"purchase",'
        b'"timestamp":"2026-01-01T10:05:00+03:00","properties":{"amount":0}}\n'
    )
    storage.put("input.jsonl", content)

    result = await make_service(storage, repository).process("input.jsonl")

    assert (result.parsed, result.stored, result.rejected) == (2, 1, 1)
    stored = await repository.get("e1")
    assert stored is not None
    assert stored.timestamp.hour == 7
    assert stored.source_key == "input.jsonl"


@pytest.mark.asyncio
async def test_processing_supports_gzipped_csv() -> None:
    storage = MemoryStorage()
    repository = MemoryEventRepository()
    csv = (
        b"event_id,user_id,event_type,timestamp,properties\n"
        b'e1,u1,page_view,2026-01-01T10:00:00Z,"{""Path"":""/home""}"\n'
    )
    storage.put("input.csv.gz", gzip.compress(csv))

    result = await make_service(storage, repository).process("input.csv.gz")

    assert result.stored == 1
    event = await repository.get("e1")
    assert event is not None
    assert event.properties == {"path": "/home"}

