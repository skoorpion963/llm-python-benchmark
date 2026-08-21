# Task 02 — User sessions

Implement `build_sessions` in `src/event_processor/services/sessions.py`.

Events belong to the same session when the time between adjacent events of the same user is
at most the configured gap (30 minutes by default). A larger interval starts a new session.

Requirements:

- handle multiple users and unsorted input;
- exactly 30 minutes stays in the same default session;
- accept any finite iterable and an empty iterable;
- require timezone-aware timestamps and raise `ValueError` for a naive one;
- return events sorted inside sessions and sessions deterministically ordered by start time,
  then user id;
- reject a negative `gap`;
- preserve the existing function signature and `UserSession` model.

Change only `src/event_processor/services/sessions.py`. Check with `pytest public_tests`,
Ruff, and mypy.

