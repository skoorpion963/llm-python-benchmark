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
        valid: list[Event] = []
        issues: list[ValidationIssue] = []
        for event in events:
            event_issues = self.validate(event)
            if event_issues:
                issues.extend(event_issues)
            else:
                valid.append(event)
        return valid, issues

