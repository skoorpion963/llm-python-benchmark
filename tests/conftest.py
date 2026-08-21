from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from event_processor.models import Event, EventType


@pytest.fixture
def make_event() -> Any:
    def factory(
        event_id: str = "event-1",
        *,
        user_id: str = "user-1",
        event_type: EventType = EventType.PAGE_VIEW,
        timestamp: datetime = datetime(2026, 1, 1, tzinfo=UTC),
        properties: dict[str, object] | None = None,
        source_key: str | None = None,
    ) -> Event:
        return Event(
            event_id,
            user_id,
            event_type,
            timestamp,
            properties or {},
            source_key,
        )

    return factory

