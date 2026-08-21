from datetime import UTC, datetime, timedelta, timezone

import pytest

from event_processor.models import Event, EventType
from event_processor.services.sessions import build_sessions


def make(event_id: str, user: str, timestamp: datetime) -> Event:
    return Event(event_id, user, EventType.PAGE_VIEW, timestamp)


def test_unsorted_multiple_users_and_boundary() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    events = iter(
        [
            make("u1-30", "u1", start + timedelta(minutes=30)),
            make("u2-40", "u2", start + timedelta(minutes=40)),
            make("u1-0", "u1", start),
            make("u2-0", "u2", start),
            make("u1-61", "u1", start + timedelta(minutes=61)),
        ]
    )
    sessions = build_sessions(events)
    assert [(s.user_id, [e.event_id for e in s.events]) for s in sessions] == [
        ("u1", ["u1-0", "u1-30"]),
        ("u2", ["u2-0"]),
        ("u2", ["u2-40"]),
        ("u1", ["u1-61"]),
    ]


def test_equal_instants_with_different_offsets() -> None:
    plus_three = timezone(timedelta(hours=3))
    events = [
        make("later", "u", datetime(2026, 1, 1, 3, 20, tzinfo=plus_three)),
        make("first", "u", datetime(2026, 1, 1, 0, 0, tzinfo=UTC)),
    ]
    assert [e.event_id for e in build_sessions(events)[0].events] == ["first", "later"]


def test_naive_timestamp_fails() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        build_sessions([make("e", "u", datetime(2026, 1, 1))])


def test_negative_gap_fails() -> None:
    with pytest.raises(ValueError):
        build_sessions([], gap=timedelta(seconds=-1))

