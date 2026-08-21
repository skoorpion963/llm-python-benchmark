from datetime import UTC, datetime

from event_processor.models import Event, EventType
from event_processor.validation.validator import EventValidator


def make(event_id: str, amount: int) -> Event:
    return Event(
        event_id,
        "u",
        EventType.PURCHASE,
        datetime.now(UTC),
        {"amount": amount},
    )


def test_one_shot_iterator_is_partitioned_in_order() -> None:
    accepted, issues = EventValidator().validate_many(
        iter([make("a", 10), make("b", 0), make("c", 20), make("d", -1)])
    )
    assert [event.event_id for event in accepted] == ["a", "c"]
    assert [issue.event_id for issue in issues] == ["b", "d"]


def test_input_is_consumed_exactly_once() -> None:
    seen: list[str] = []

    def events():
        for event_id in ["a", "b"]:
            seen.append(event_id)
            yield make(event_id, 1)

    accepted, issues = EventValidator().validate_many(events())
    assert [event.event_id for event in accepted] == ["a", "b"]
    assert issues == []
    assert seen == ["a", "b"]

