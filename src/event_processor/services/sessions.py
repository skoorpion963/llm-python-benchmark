from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from datetime import timedelta

from event_processor.models import Event, UserSession

DEFAULT_SESSION_GAP = timedelta(minutes=30)


def build_sessions(
    events: Iterable[Event], *, gap: timedelta = DEFAULT_SESSION_GAP
) -> list[UserSession]:
    """Group each user's sorted events; exactly ``gap`` remains one session."""

    if gap < timedelta(0):
        raise ValueError("gap must not be negative")
    grouped: dict[str, list[Event]] = defaultdict(list)
    for event in events:
        if event.timestamp.tzinfo is None or event.timestamp.utcoffset() is None:
            raise ValueError("session timestamps must be timezone-aware")
        grouped[event.user_id].append(event)

    sessions: list[UserSession] = []
    for user_id, user_events in grouped.items():
        ordered = sorted(user_events, key=lambda event: (event.timestamp, event.event_id))
        current: list[Event] = []
        for event in ordered:
            if current and event.timestamp - current[-1].timestamp > gap:
                sessions.append(_make_session(user_id, current))
                current = []
            current.append(event)
        if current:
            sessions.append(_make_session(user_id, current))
    return sorted(sessions, key=lambda session: (session.started_at, session.user_id))


def _make_session(user_id: str, events: list[Event]) -> UserSession:
    return UserSession(user_id, events[0].timestamp, events[-1].timestamp, tuple(events))

