# Task 10 — Track event provenance across the application

Add optional event provenance while preserving existing clients. Every event persisted by
`ProcessingService.process(key)` must store that `key` as `source_key`.

Requirements:

- add `Event.source_key: str | None = None` without breaking positional construction;
- preserve source information through transformation;
- add `EventRepository.list_by_source(source_key)` and implement it in memory with the same
  deterministic ordering as `list_events`;
- extend `Statistics` and `calculate_statistics` with counts for non-`None` source keys;
- keep processing streaming and keep `ProcessingService.process` unchanged;
- preserve old behavior for directly constructed events with no source.

You may change only these files:

- `src/event_processor/models.py`
- `src/event_processor/transformers/base.py`
- `src/event_processor/transformers/event_transformer.py`
- `src/event_processor/repositories/base.py`
- `src/event_processor/repositories/memory.py`
- `src/event_processor/services/statistics.py`
- `src/event_processor/services/processing.py`

This is a cross-file task: inspect parsers, validation, repository and integration tests
before editing. Run public tests, all baseline tests, Ruff, and mypy.

