from datetime import UTC, datetime

import pytest

from event_processor.models import Event, EventType
from event_processor.repositories.memory import MemoryEventRepository
from event_processor.services.statistics import calculate_statistics
from event_processor.transformers.event_transformer import EventTransformer


def test_source_field_is_optional_and_transformer_can_attach_it() -> None:
    event = Event("e", "u", EventType.LOGIN, datetime.now(UTC), {" Key ": "value"})
    assert event.source_key is None
    transformed = EventTransformer().transform(event, source_key="events/input.jsonl")
    assert transformed.source_key == "events/input.jsonl"
    assert transformed.properties == {"key": "value"}


@pytest.mark.asyncio
async def test_repository_and_statistics_expose_source() -> None:
    event = Event("e", "u", EventType.LOGIN, datetime.now(UTC), source_key="one.jsonl")
    repository = MemoryEventRepository()
    await repository.save_many([event])
    assert await repository.list_by_source("one.jsonl") == [event]
    assert calculate_statistics([event]).event_count_by_source == {"one.jsonl": 1}

