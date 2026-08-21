from __future__ import annotations

from collections.abc import Iterator
from typing import BinaryIO, Protocol

from event_processor.models import Event


class EventParser(Protocol):
    def parse(self, reader: BinaryIO) -> Iterator[Event]: ...

