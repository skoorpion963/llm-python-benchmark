# Task 09 — Add transparent gzip input

Add transparent gzip support without changing `ProcessingService.process(key)` or storage
implementations. Plain `.csv` and `.jsonl` behavior must remain unchanged. Compressed inputs
use `.csv.gz` or `.jsonl.gz`, case-insensitively.

Use streaming decompression: never read the complete compressed object. The parser registry
must select a parser from the inner suffix, and all resources must close when parsing or
persistence raises.

Allowed production files:

- `src/event_processor/utils/compression.py`
- `src/event_processor/parsers/registry.py`
- `src/event_processor/services/processing.py`

Do not extend `Storage`, change parser interfaces, or add dependencies. Run public tests and
the baseline tests before finishing.

