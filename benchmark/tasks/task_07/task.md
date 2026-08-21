# Task 07 — Stream a very large reader

`iter_nonempty_lines` currently reads the complete input into memory. Inputs may be much
larger than RAM.

Rewrite it so that it reads incrementally and never calls `read()` without a bounded size.
It must strip whitespace, skip empty lines, preserve order, reject a line larger than
`max_line_bytes` with `ParseError`, reject a non-positive limit, and remain a lazy iterator.

The evaluator uses an instrumented reader rather than a huge fixture. Change only
`src/event_processor/services/streaming.py`; preserve the function signature. Check with
`pytest public_tests`, Ruff, and mypy.

