from __future__ import annotations

from collections.abc import Iterable

from event_processor.models import Event, ValidationIssue
from event_processor.validation.rules import ValidationRule, default_rules


class EventValidator:
    def __init__(self, rules: Iterable[ValidationRule] | None = None) -> None:
        self._rules = tuple(rules) if rules is not None else default_rules()

    def validate(self, event: Event) -> tuple[ValidationIssue, ...]:
        return tuple(issue for rule in self._rules if (issue := rule.check(event)) is not None)

    def validate_many(
        self, events: Iterable[Event]
    ) -> tuple[list[Event], list[ValidationIssue]]:
        issues_by_id = {event.event_id: self.validate(event) for event in events}
        valid = [event for event in events if not issues_by_id[event.event_id]]
        issues = [issue for event_issues in issues_by_id.values() for issue in event_issues]
        return valid, issues

