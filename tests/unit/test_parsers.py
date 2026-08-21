from io import BytesIO

import pytest

from event_processor.exceptions import ParseError, UnsupportedFormat
from event_processor.models import EventType, FileFormat
from event_processor.parsers.csv_parser import CsvEventParser
from event_processor.parsers.jsonl_parser import JsonlEventParser
from event_processor.parsers.registry import ParserRegistry


def test_csv_parser_reads_properties() -> None:
    data = (
        b'event_id,user_id,event_type,timestamp,properties\n'
        b'e1,u1,purchase,2026-01-01T10:00:00Z,"{""amount"": 12}"\n'
    )
    event = next(CsvEventParser().parse(BytesIO(data)))
    assert event.event_type is EventType.PURCHASE
    assert event.properties == {"amount": 12}


def test_jsonl_parser_skips_blank_lines() -> None:
    data = (
        b"\n"
        b'{"event_id":"e1","user_id":"u1","event_type":"login",'
        b'"timestamp":"2026-01-01T10:00:00+00:00"}\n'
    )
    assert [event.event_id for event in JsonlEventParser().parse(BytesIO(data))] == ["e1"]


def test_jsonl_parse_error_reports_line() -> None:
    with pytest.raises(ParseError, match="line 2"):
        list(JsonlEventParser().parse(BytesIO(b"\nnot-json\n")))


def test_registry_handles_gzip_suffix() -> None:
    csv_parser = CsvEventParser()
    registry = ParserRegistry({FileFormat.CSV: csv_parser})
    assert registry.for_key("archive/events.CSV.GZ") is csv_parser
    with pytest.raises(UnsupportedFormat):
        registry.for_key("events.xml")

