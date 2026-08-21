from datetime import datetime

from event_processor.models import EventType
from event_processor.validation.validator import EventValidator


def test_validator_partitions_events(make_event: object) -> None:
    factory = make_event  # pytest fixture is intentionally dynamically typed
    valid = factory("good")  # type: ignore[operator]
    invalid = factory(  # type: ignore[operator]
        "bad",
        event_type=EventType.PURCHASE,
        properties={"amount": 0},
    )
    accepted, issues = EventValidator().validate_many(iter([valid, invalid]))
    assert accepted == [valid]
    assert [issue.code for issue in issues] == ["invalid_purchase_amount"]


def test_validator_reports_naive_time(make_event: object) -> None:
    event = make_event(timestamp=datetime(2026, 1, 1))  # type: ignore[operator]
    assert EventValidator().validate(event)[0].code == "naive_timestamp"

