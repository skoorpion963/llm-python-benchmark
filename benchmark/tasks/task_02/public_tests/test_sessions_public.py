from datetime import UTC, datetime, timedelta

from event_processor.models import Event, EventType
from event_processor.services.sessions import build_sessions


def event(event_id: str, minutes: int) -> Event:
    return Event(
        event_id,
        "user",
        EventType.LOGIN,
        datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=minutes),
    )


def test_splits_after_more_than_thirty_minutes() -> None:
    sessions = build_sessions([event("a", 0), event("b", 31)])
    assert [[item.event_id for item in session.events] for session in sessions] == [["a"], ["b"]]


def test_empty() -> None:
    assert build_sessions([]) == []

