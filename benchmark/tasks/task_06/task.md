# Task 06 — Bounded async concurrency

Improve `fetch_many` in `src/event_processor/services/fetching.py`. The current version is
correct but sequential and too slow.

Requirements:

- run multiple `client.fetch` calls concurrently;
- never exceed `max_concurrency` active calls;
- preserve input order in the returned list;
- propagate fetch exceptions and leave no background tasks running;
- handle an empty iterable;
- raise `ValueError` when `max_concurrency <= 0`;
- do not change `AsyncFetcher` or the function signature;
- do not create an unbounded number of tasks for a large input.

Change only the fetching module. Check with `pytest public_tests`, Ruff, and mypy.

