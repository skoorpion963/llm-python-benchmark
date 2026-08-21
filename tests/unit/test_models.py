from datetime import UTC, datetime

import pytest

from event_processor.models import Event, EventType, FileMetadata, ProcessingResult


def test_event_defensively_copies_properties() -> None:
    properties: dict[str, object] = {"path": "/home"}
    event = Event("e", "u", EventType.PAGE_VIEW, datetime.now(UTC), properties)
    properties["path"] = "/changed"
    assert event.properties["path"] == "/home"
    with pytest.raises(TypeError):
        event.properties["new"] = True  # type: ignore[index]


def test_file_metadata_requires_aware_time() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        FileMetadata("key", 1, datetime(2026, 1, 1))


def test_processing_counts_must_balance() -> None:
    with pytest.raises(ValueError, match="add up"):
        ProcessingResult("key", parsed=2, stored=1, rejected=0)

