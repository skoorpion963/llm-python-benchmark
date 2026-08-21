# Task 05 — Tests that catch statistics regressions

Improve `tests/test_statistics_submission.py` with focused pytest tests for
`calculate_statistics`. Production code must not be changed.

Your suite should verify totals, unique users, counts by event type and source, chronological
bounds, empty input, unsorted input, and support for a one-shot iterable. The evaluator will
run your tests against the correct implementation and several realistic mutants. Good tests
must pass against the correct code and fail against buggy implementations.

Do not inspect or modify evaluator files. Keep tests deterministic. You may change only
`tests/test_statistics_submission.py`. Check with:

```bash
pytest tests/test_statistics_submission.py public_tests
ruff check tests/test_statistics_submission.py
```

