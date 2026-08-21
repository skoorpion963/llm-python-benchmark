# Task 01 — Lazy batching

Implement `chunked` in `src/event_processor/utils/batching.py`.

Requirements:

- accept any iterable, including one-shot generators;
- return an iterator and consume no input before iteration starts;
- never materialize the complete input;
- emit lists of at most `batch_size`, including the final partial batch;
- raise `ValueError` when `batch_size <= 0`;
- support infinite iterables when the caller takes only a finite number of batches.

You may change only `src/event_processor/utils/batching.py`. Do not change the public tests,
function name, arguments, or return contract. Check with:

```bash
pytest public_tests
ruff check src/event_processor/utils/batching.py
mypy src/event_processor/utils/batching.py
```

