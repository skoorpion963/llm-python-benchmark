from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from event_processor.models import Event, EventType, Statistics


def calculate_statistics(events: Iterable[Event]) -> Statistics:
    total = 0
    users: set[str] = set()
    by_type: Counter[EventType] = Counter()
    by_source: Counter[str] = Counter()
    first = None
    last = None

    for event in events:
        total += 1
        users.add(event.user_id)
        by_type[event.event_type] += 1
        if event.source_key is not None:
            by_source[event.source_key] += 1
        if first is None or event.timestamp < first:
            first = event.timestamp
        if last is None or event.timestamp > last:
            last = event.timestamp

    return Statistics(total, len(users), by_type, by_source, first, last)

