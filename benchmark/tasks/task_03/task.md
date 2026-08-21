# Task 03 — Empty validation result from a generator

`ProcessingService` works when a parser returns a list, but a new streaming parser returns a
generator. Its events are parsed, yet `EventValidator.validate_many` unexpectedly returns no
valid events. The parser and service have been verified independently.

Find the root cause and fix it without changing any public API. The input may be a one-shot
iterator and must be consumed exactly once. Preserve issue ordering and event ordering.

Change only `src/event_processor/validation/validator.py`. Do not materialize the complete
iterable as a workaround. Check with `pytest public_tests`, Ruff, and mypy.

