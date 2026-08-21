from __future__ import annotations

from pathlib import PurePosixPath

from event_processor.exceptions import UnsupportedFormat
from event_processor.models import FileFormat
from event_processor.parsers.base import EventParser


class ParserRegistry:
    def __init__(self, parsers: dict[FileFormat, EventParser]) -> None:
        self._parsers = dict(parsers)

    def for_key(self, key: str) -> EventParser:
        name = key.casefold()
        if name.endswith(".gz"):
            name = name[:-3]
        suffix = PurePosixPath(name).suffix.removeprefix(".")
        try:
            file_format = FileFormat(suffix)
            return self._parsers[file_format]
        except (ValueError, KeyError) as exc:
            raise UnsupportedFormat(key) from exc

