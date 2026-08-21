from __future__ import annotations

from dataclasses import replace

from event_processor.models import Event
from event_processor.utils.datetime import to_utc


class EventTransformer:
    def transform(self, event: Event, *, source_key: str | None = None) -> Event:
        normalized_properties = {
            key.strip().casefold(): value
            for key, value in event.properties.items()
            if key.strip()
        }
        return replace(
            event,
            timestamp=to_utc(event.timestamp),
            properties=normalized_properties,
            source_key=source_key if source_key is not None else event.source_key,
        )

