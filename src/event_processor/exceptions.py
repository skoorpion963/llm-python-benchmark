"""Domain exceptions exposed by the event processor."""


class EventProcessorError(Exception):
    """Base class for expected application errors."""


class StorageKeyNotFound(EventProcessorError, KeyError):
    """A requested opaque storage key does not exist."""


class UnsafeStorageKey(EventProcessorError, ValueError):
    """A local storage key would escape the configured root."""


class ParseError(EventProcessorError, ValueError):
    """An input record cannot be converted to an event."""

    def __init__(self, message: str, *, line_number: int | None = None) -> None:
        self.line_number = line_number
        location = f" at line {line_number}" if line_number is not None else ""
        super().__init__(f"{message}{location}")


class UnsupportedFormat(EventProcessorError, ValueError):
    """No registered parser can handle a file key."""


class DuplicateEvent(EventProcessorError):
    """An atomic repository write contains an existing event id."""


class RetryExhausted(EventProcessorError):
    """Retry configuration is invalid or no attempt can be made."""

