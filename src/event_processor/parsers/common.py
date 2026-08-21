from __future__ import annotations

import json
from collections.abc import Mapping

from event_processor.exceptions import ParseError
from event_processor.models import Event, EventType
from event_processor.utils.datetime import parse_datetime


def event_from_mapping(data: Mapping[str, object], *, line_number: int) -> Event:
    try:
        event_id = _required_string(data, "event_id")
        user_id = _required_string(data, "user_id")
        event_type = EventType(_required_string(data, "event_type"))
        timestamp = parse_datetime(_required_string(data, "timestamp"))
        properties = _properties(data.get("properties", {}))
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ParseError(str(exc), line_number=line_number) from exc
    return Event(event_id, user_id, event_type, timestamp, properties)


def _required_string(data: Mapping[str, object], name: str) -> str:
    value = data[name]
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    return value


def _properties(value: object) -> Mapping[str, object]:
    if isinstance(value, str):
        decoded = json.loads(value) if value else {}
    else:
        decoded = value
    if not isinstance(decoded, dict) or not all(isinstance(key, str) for key in decoded):
        raise TypeError("properties must be an object")
    return decoded

