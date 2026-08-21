from __future__ import annotations

import json
from collections.abc import Iterator
from io import TextIOWrapper
from typing import BinaryIO

from event_processor.exceptions import ParseError
from event_processor.models import Event
from event_processor.parsers.common import event_from_mapping


class JsonlEventParser:
    def parse(self, reader: BinaryIO) -> Iterator[Event]:
        text = TextIOWrapper(reader, encoding="utf-8")
        try:
            for line_number, line in enumerate(text, start=1):
                if not line.strip():
                    continue
                try:
                    payload: object = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ParseError("invalid JSON", line_number=line_number) from exc
                if not isinstance(payload, dict):
                    raise ParseError("JSONL record must be an object", line_number=line_number)
                yield event_from_mapping(payload, line_number=line_number)
        finally:
            text.detach()

