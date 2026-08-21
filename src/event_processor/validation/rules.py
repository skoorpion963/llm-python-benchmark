from __future__ import annotations

from typing import Protocol

from event_processor.models import Event, EventType, ValidationIssue


class ValidationRule(Protocol):
    def check(self, event: Event) -> ValidationIssue | None: ...


class IdentifierRule:
    def check(self, event: Event) -> ValidationIssue | None:
        if not event.event_id.strip() or not event.user_id.strip():
            return ValidationIssue(
                "missing_identifier",
                "event_id and user_id must not be blank",
                event.event_id or None,
            )
        return None


class AwareTimestampRule:
    def check(self, event: Event) -> ValidationIssue | None:
        if event.timestamp.tzinfo is None or event.timestamp.utcoffset() is None:
            return ValidationIssue(
                "naive_timestamp",
                "timestamp must include a UTC offset",
                event.event_id,
            )
        return None


class PurchaseAmountRule:
    def check(self, event: Event) -> ValidationIssue | None:
        if event.event_type is not EventType.PURCHASE:
            return None
        amount = event.properties.get("amount")
        if isinstance(amount, bool) or not isinstance(amount, int | float) or amount <= 0:
            return ValidationIssue(
                "invalid_purchase_amount",
                "purchase amount must be a positive number",
                event.event_id,
            )
        return None


def default_rules() -> tuple[ValidationRule, ...]:
    return IdentifierRule(), AwareTimestampRule(), PurchaseAmountRule()
