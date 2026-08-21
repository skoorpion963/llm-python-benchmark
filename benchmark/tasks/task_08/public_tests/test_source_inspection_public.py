from event_processor.services.source_inspection import describe_source
from event_processor.storage.memory import MemoryStorage


def test_existing_and_missing_source() -> None:
    storage = MemoryStorage()
    storage.put("events.jsonl", b"0123456789abcdefghijkl", content_type="application/x-ndjson")
    description = describe_source(storage, "events.jsonl")
    assert description is not None
    assert description.size == 22
    assert description.starts_with == b"0123456789abcdef"
    assert describe_source(storage, "missing") is None

