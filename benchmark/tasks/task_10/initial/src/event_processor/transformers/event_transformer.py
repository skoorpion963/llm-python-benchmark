from __future__ import annotations

from dataclasses import replace

from event_processor.models import Event
from event_processor.utils.datetime import to_utc


class EventTransformer:
    def transform(self, event: Event) -> Event:
        normalized_properties = {
            key.strip().casefold(): value
            for key, value in event.properties.items()
            if key.strip()
        }
        return replace(event, timestamp=to_utc(event.timestamp), properties=normalized_properties)

