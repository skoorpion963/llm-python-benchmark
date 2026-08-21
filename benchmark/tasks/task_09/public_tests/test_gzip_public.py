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


def service(storage: MemoryStorage, repository: MemoryEventRepository) -> ProcessingService:
    registry = ParserRegistry(
        {FileFormat.CSV: CsvEventParser(), FileFormat.JSONL: JsonlEventParser()}
    )
    return ProcessingService(
        storage, registry, EventValidator(), EventTransformer(), repository, batch_size=1
    )


@pytest.mark.asyncio
async def test_plain_jsonl_remains_supported() -> None:
    storage = MemoryStorage()
    repository = MemoryEventRepository()
    data = (
        b'{"event_id":"plain","user_id":"u","event_type":"login",'
        b'"timestamp":"2026-01-01T00:00:00Z"}\n'
    )
    storage.put("plain.jsonl", data)
    assert (await service(storage, repository).process("plain.jsonl")).stored == 1


@pytest.mark.asyncio
async def test_gzipped_csv_is_supported() -> None:
    storage = MemoryStorage()
    repository = MemoryEventRepository()
    data = (
        b"event_id,user_id,event_type,timestamp,properties\n"
        b"zipped,u,page_view,2026-01-01T00:00:00Z,{}\n"
    )
    storage.put("events.csv.gz", gzip.compress(data))
    assert (await service(storage, repository).process("events.csv.gz")).stored == 1

