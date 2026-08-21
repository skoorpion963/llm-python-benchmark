from datetime import UTC, datetime

from event_processor.models import Event, EventType
from event_processor.validation.validator import EventValidator


def test_list_is_partitioned() -> None:
    valid = Event("good", "u", EventType.LOGIN, datetime.now(UTC))
    invalid = Event(
        "bad",
        "u",
        EventType.PURCHASE,
        datetime.now(UTC),
        {"amount": 0},
    )
    accepted, issues = EventValidator().validate_many([valid, invalid])
    assert accepted == [valid]
    assert [issue.event_id for issue in issues] == ["bad"]

