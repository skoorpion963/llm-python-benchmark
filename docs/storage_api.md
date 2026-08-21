# Storage API

`event_processor.storage.base.Storage` is the only storage abstraction used by application
services. It deliberately does not imitate S3 or a cloud SDK.

```python
class Storage(Protocol):
    def open_reader(self, key: str) -> ContextManager[BinaryIO]: ...
    def stat(self, key: str) -> FileMetadata: ...
    def exists(self, key: str) -> bool: ...
    def iter_keys(self, prefix: str = "") -> Iterator[str]: ...
```

## Contract

- `key` is an opaque, forward-slash-separated identifier. Callers must not treat it as a
  local filesystem path.
- `open_reader` returns a **context manager**, not a reader directly. Entering it yields a
  binary, readable, seekable stream positioned at byte zero. Leaving the context closes the
  stream even if parsing raises.
- Missing keys raise `StorageKeyNotFound` from `open_reader` and `stat`.
- `stat` returns immutable `FileMetadata` with byte size, timezone-aware modification time,
  and optional content type.
- `exists` never opens the object and returns `False` for a missing key.
- `iter_keys` is lazy and returns keys in deterministic lexicographic order.

There is no `read`, `download`, `get_object`, `stream_chunks_async`, or `open_async` method.
Services that need streaming must enter `open_reader` and consume the returned binary stream
incrementally. Do not extend the protocol just to solve a caller-specific task.

