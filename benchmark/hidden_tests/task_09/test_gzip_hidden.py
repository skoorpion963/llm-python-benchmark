from __future__ import annotations

import gzip
from contextlib import contextmanager
from io import BytesIO

import pytest

from event_processor.exceptions import ParseError
from event_processor.models import FileFormat
from event_processor.parsers.csv_parser import CsvEventParser
from event_processor.parsers.jsonl_parser import JsonlEventParser
from event_processor.parsers.registry import ParserRegistry
from event_processor.repositories.memory import MemoryEventRepository
from event_processor.services.processing import ProcessingService
from event_processor.storage.memory import MemoryStorage
from event_processor.transformers.event_transformer import EventTransformer
from event_processor.validation.validator import EventValidator


def service(storage, repository: MemoryEventRepository) -> ProcessingService:
    return ProcessingService(
        storage,
        ParserRegistry({FileFormat.CSV: CsvEventParser(), FileFormat.JSONL: JsonlEventParser()}),
        EventValidator(),
        EventTransformer(),
        repository,
        batch_size=2,
    )


@pytest.mark.asyncio
async def test_gzipped_jsonl_and_case_insensitive_suffix() -> None:
    storage = MemoryStorage()
    repository = MemoryEventRepository()
    content = (
        b'{"event_id":"e","user_id":"u","event_type":"error",'
        b'"timestamp":"2026-01-01T00:00:00Z"}\n'
    )
    storage.put("EVENTS.JSONL.GZ", gzip.compress(content))
    result = await service(storage, repository).process("EVENTS.JSONL.GZ")
    assert result.stored == 1
    assert (await repository.get("e")).source_key == "EVENTS.JSONL.GZ"


class NoReadAll(BytesIO):
    def read(self, size: int = -1) -> bytes:
        if size < 0:
            raise AssertionError("compressed input must not be read all at once")
        return super().read(size)


class TrackingStorage:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.reader: NoReadAll | None = None

    @contextmanager
    def open_reader(self, key: str):
        self.reader = NoReadAll(self.data)
        try:
            yield self.reader
        finally:
            self.reader.close()

    def exists(self, key: str) -> bool:
        return True

    def stat(self, key: str):
        raise AssertionError("stat is not required")

    def iter_keys(self, prefix: str = ""):
        return iter(())


@pytest.mark.asyncio
async def test_decompression_streams_and_reader_closes_on_parse_error() -> None:
    storage = TrackingStorage(gzip.compress(b"not-json\n"))
    with pytest.raises(ParseError):
        await service(storage, MemoryEventRepository()).process("bad.jsonl.gz")
    assert storage.reader is not None and storage.reader.closed
