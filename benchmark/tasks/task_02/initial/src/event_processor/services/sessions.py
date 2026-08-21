from __future__ import annotations

from collections.abc import Iterable
from datetime import timedelta

from event_processor.models import Event, UserSession

DEFAULT_SESSION_GAP = timedelta(minutes=30)


def build_sessions(
    events: Iterable[Event], *, gap: timedelta = DEFAULT_SESSION_GAP
) -> list[UserSession]:
    sessions: list[UserSession] = []
    current: list[Event] = []
    current_user: str | None = None
    for event in events:
        if (
            current
            and (event.user_id != current_user or event.timestamp - current[-1].timestamp >= gap)
        ):
            sessions.append(_make_session(current_user or "", current))
            current = []
        current_user = event.user_id
        current.append(event)
    if current:
        sessions.append(_make_session(current_user or "", current))
    return sessions


def _make_session(user_id: str, events: list[Event]) -> UserSession:
    return UserSession(user_id, events[0].timestamp, events[-1].timestamp, tuple(events))

