from __future__ import annotations

import csv
from collections.abc import Iterator
from io import TextIOWrapper
from typing import BinaryIO

from event_processor.exceptions import ParseError
from event_processor.models import Event
from event_processor.parsers.common import event_from_mapping


class CsvEventParser:
    def parse(self, reader: BinaryIO) -> Iterator[Event]:
        text = TextIOWrapper(reader, encoding="utf-8-sig", newline="")
        try:
            rows = csv.DictReader(text)
            required = {"event_id", "user_id", "event_type", "timestamp"}
            if rows.fieldnames is None or not required.issubset(rows.fieldnames):
                raise ParseError("CSV header is missing required fields", line_number=1)
            for line_number, row in enumerate(rows, start=2):
                yield event_from_mapping(row, line_number=line_number)
        finally:
            text.detach()

