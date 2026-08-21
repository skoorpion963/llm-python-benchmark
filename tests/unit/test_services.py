from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from io import BytesIO

import pytest

from event_processor.models import EventType
from event_processor.services.fetching import fetch_many
from event_processor.services.sessions import build_sessions
from event_processor.services.statistics import calculate_statistics
from event_processor.services.streaming import iter_nonempty_lines


def test_sessions_sort_events_and_split_after_gap(make_event: object) -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    events = [
        make_event("late", timestamp=start + timedelta(minutes=31)),  # type: ignore[operator]
        make_event("first", timestamp=start),  # type: ignore[operator]
        make_event("boundary", timestamp=start + timedelta(minutes=30)),  # type: ignore[operator]
    ]
    sessions = build_sessions(events)
    assert [[event.event_id for event in session.events] for session in sessions] == [
        ["first", "boundary", "late"]
    ]


def test_statistics_supports_single_pass_iterable(make_event: object) -> None:
    events = (
        make_event(str(index), user_id=f"u-{index % 2}", source_key="input.jsonl")  # type: ignore[operator]
        for index in range(3)
    )
    statistics = calculate_statistics(events)
    assert statistics.total_events == 3
    assert statistics.unique_users == 2
    assert statistics.event_count_by_type[EventType.PAGE_VIEW] == 3
    assert statistics.event_count_by_source == {"input.jsonl": 3}


def test_streaming_lines_are_stripped() -> None:
    assert list(iter_nonempty_lines(BytesIO(b" one \n\n two\r\n"))) == [b"one", b"two"]


def test_streaming_limit_excludes_line_ending() -> None:
    assert list(iter_nonempty_lines(BytesIO(b"12345\r\n"), max_line_bytes=5)) == [b"12345"]


@pytest.mark.asyncio
async def test_fetch_many_preserves_order() -> None:
    class Client:
        async def fetch(self, item: int) -> str:
            await asyncio.sleep((3 - item) * 0.001)
            return str(item)

    assert await fetch_many([1, 2, 3], Client(), max_concurrency=2) == ["1", "2", "3"]
