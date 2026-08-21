import pytest

from event_processor.exceptions import DuplicateEvent
from event_processor.repositories.memory import MemoryEventRepository


@pytest.mark.asyncio
async def test_repository_batch_is_atomic(make_event: object) -> None:
    repository = MemoryEventRepository()
    existing = make_event("e1")  # type: ignore[operator]
    await repository.save_many([existing])
    with pytest.raises(DuplicateEvent):
        await repository.save_many([make_event("e2"), make_event("e1")])  # type: ignore[operator]
    assert await repository.count() == 1


@pytest.mark.asyncio
async def test_repository_filters_source(make_event: object) -> None:
    repository = MemoryEventRepository()
    await repository.save_many(  # type: ignore[arg-type]
        [make_event("a", source_key="one"), make_event("b", source_key="two")]
    )
    assert [event.event_id for event in await repository.list_by_source("one")] == ["a"]

