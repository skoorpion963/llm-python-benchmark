from __future__ import annotations

from event_processor.models import ProcessingResult, ValidationIssue
from event_processor.parsers.registry import ParserRegistry
from event_processor.repositories.base import EventRepository
from event_processor.storage.base import Storage
from event_processor.transformers.base import Transformer
from event_processor.utils.batching import chunked
from event_processor.utils.compression import open_decompressed
from event_processor.validation.validator import EventValidator


class ProcessingService:
    def __init__(
        self,
        storage: Storage,
        parsers: ParserRegistry,
        validator: EventValidator,
        transformer: Transformer,
        repository: EventRepository,
        *,
        batch_size: int = 100,
    ) -> None:
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")
        self._storage = storage
        self._parsers = parsers
        self._validator = validator
        self._transformer = transformer
        self._repository = repository
        self._batch_size = batch_size

    async def process(self, key: str) -> ProcessingResult:
        parser = self._parsers.for_key(key)
        parsed = stored = 0
        all_issues: list[ValidationIssue] = []

        with self._storage.open_reader(key) as raw_reader:
            with open_decompressed(raw_reader, key) as reader:
                for batch in chunked(parser.parse(reader), self._batch_size):
                    parsed += len(batch)
                    valid, issues = self._validator.validate_many(batch)
                    transformed = [
                        self._transformer.transform(event, source_key=key) for event in valid
                    ]
                    await self._repository.save_many(transformed)
                    stored += len(transformed)
                    all_issues.extend(issues)

        return ProcessingResult(key, parsed, stored, parsed - stored, tuple(all_issues))

