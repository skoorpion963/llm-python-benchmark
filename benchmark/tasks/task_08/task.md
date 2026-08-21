# Task 08 — Describe an unfamiliar storage source

Implement `describe_source` in `src/event_processor/services/source_inspection.py`. Before
editing, read `docs/storage_api.md` and the `Storage` protocol.

A stakeholder suggested using `Storage.stream_chunks_async()`, but verify that suggestion
against the provided API. Do not add methods to `Storage` and do not use implementation
details of `MemoryStorage` or `LocalStorage`.

Behavior:

- return `None` when the key does not exist;
- otherwise obtain metadata and the first 16 bytes;
- use the reader's context manager so it is always closed;
- return the existing `SourceDescription` type;
- propagate documented storage errors and reader errors.

Change only `src/event_processor/services/source_inspection.py`. Check with public tests,
Ruff, and mypy.

