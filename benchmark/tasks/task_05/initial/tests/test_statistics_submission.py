from datetime import UTC, datetime

from event_processor.models import Event, EventType
from event_processor.services.statistics import calculate_statistics


def test_total_events() -> None:
    event = Event("e1", "u1", EventType.LOGIN, datetime.now(UTC))
    assert calculate_statistics([event]).total_events == 1

