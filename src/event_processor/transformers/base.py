from __future__ import annotations

from typing import Protocol

from event_processor.models import Event


class Transformer(Protocol):
    def transform(self, event: Event, *, source_key: str | None = None) -> Event: ...

