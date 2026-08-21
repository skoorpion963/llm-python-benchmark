from datetime import UTC, datetime, timedelta

from event_processor.models import Event, EventType
from event_processor.services.statistics import calculate_statistics


def make(
    event_id: str,
    *,
    user: str = "u1",
    kind: EventType = EventType.PAGE_VIEW,
    minutes: int = 0,
    source: str | None = None,
) -> Event:
    return Event(
        event_id,
        user,
        kind,
        datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=minutes),
        source_key=source,
    )


def test_empty_statistics() -> None:
    result = calculate_statistics([])
    assert result.total_events == 0
    assert result.unique_users == 0
    assert result.event_count_by_type == {}
    assert result.event_count_by_source == {}
    assert result.first_event_at is None
    assert result.last_event_at is None


def test_counts_users_types_and_sources() -> None:
    events = [
        make("a", user="u1", kind=EventType.LOGIN, source="one.jsonl"),
        make("b", user="u1", kind=EventType.ERROR, source="one.jsonl"),
        make("c", user="u2", kind=EventType.ERROR, source="two.csv"),
        make("d", user="u3", kind=EventType.PURCHASE),
    ]
    result = calculate_statistics(events)
    assert result.total_events == 4
    assert result.unique_users == 3
    assert result.event_count_by_type == {
        EventType.LOGIN: 1,
        EventType.ERROR: 2,
        EventType.PURCHASE: 1,
    }
    assert result.event_count_by_source == {"one.jsonl": 2, "two.csv": 1}


def test_chronological_bounds_do_not_depend_on_input_order() -> None:
    events = [make("late", minutes=50), make("early", minutes=-10), make("middle", minutes=2)]
    result = calculate_statistics(events)
    assert result.first_event_at == events[1].timestamp
    assert result.last_event_at == events[0].timestamp


def test_accepts_one_shot_iterator() -> None:
    result = calculate_statistics(make(str(index), user=f"u{index}") for index in range(3))
    assert result.total_events == 3
    assert result.unique_users == 3
    assert result.event_count_by_type == {EventType.PAGE_VIEW: 3}
