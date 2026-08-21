# LegacyImporter review

1. **Critical — class-wide dedupe state.** `_dedupe_seen` is mutable shared state across all
   importer instances, requests, repositories, and tests. IDs from an unrelated import can be
   silently skipped and the set grows forever. Make dedupe scope explicit, preferably local to
   one atomic import or repository-backed with a uniqueness constraint.
2. **Critical — race in deduplication.** The membership check and `add` on the shared seen set
   are not one atomic application operation. Concurrent `import_many` calls can both pass the
   check, or one can suppress the other before persistence. Let the repository decide uniqueness
   atomically and handle an exact duplicate according to a documented policy.
3. **Critical — resource leak on exceptions.** Manually calling `__enter__` and reaching
   `__exit__` only on success leaks the reader if `read`, parse, or save raises. Use `with
   self._storage.open_reader(key) as reader:` around the full consumption scope.
4. **Major — unbounded memory.** `reader.read()` loads the entire file, then `BytesIO`, parser,
   and `list(...)` create more full-size representations. Parse the storage reader directly and
   persist bounded batches.
5. **Critical — partial non-atomic import.** Calling `save_many([event])` per event makes a file
   partially visible when a later record fails. Decide the transaction boundary; if file-level
   atomicity is required, expose an appropriate repository operation. Otherwise report a clear
   partial result and checkpoint safely. Batching also removes needless await overhead.
6. **Critical — seen before save causes data loss.** An ID is added to the dedupe cache before
   persistence. A transient save failure means every later attempt skips that event permanently.
   Record success only after commit, or remove the process cache entirely.
7. **Major — DuplicateEvent is swallowed.** `continue` treats any duplicate as success without
   checking whether stored content matches. Report a conflicting duplicate; only an identical,
   explicitly idempotent replay may be ignored.
8. **Major — broad exception handling misreports success.** Catching every `Exception` converts
   repository cancellation and programming defects into strings and returns a normal summary.
   Catch documented recoverable domain exceptions only and propagate unexpected failures.
9. **Major — import_many hides failures.** `return_exceptions=True` followed by filtering drops
   every failed key from the result. Propagate an aggregate error or return a typed outcome for
   every input key.
10. **Major — unbounded task creation.** One task is created per key, so a large list can exhaust
    memory and overwhelm storage/repository concurrency. Use a bounded worker pool.
11. **Major — unsafe whole-file retry.** `retry_import` repeats a non-idempotent operation after
    partial persistence, while duplicate swallowing masks the resulting inconsistency. Retry only
    documented transient operations with idempotency or resume checkpoints and backoff.
12. **Minor — preview ignores its limit while reading.** `preview` parses all events and slices
    afterward, causing avoidable memory and work. Stop parsing after `limit`, and validate a
    non-negative limit.

## Remediation order

First define atomicity/idempotency and move dedupe to the repository. Then restore context-manager
cleanup and exception propagation. Next introduce bounded streaming batches and bounded
concurrency. Finally make retry and preview follow those contracts and add concurrent failure
tests.
