"""Validate native JSON-shaped SDK output before passing it into source contracts."""

from typing import cast

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.validation import finite


def record(value: object) -> dict[str, object]:
    """Require an SDK object with native string keys."""
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise SourceError("SDK returned an invalid object", operation="read")
    return cast(dict[str, object], value)


def sequence(value: object) -> list[object]:
    """Require an SDK array without silently consuming arbitrary iterators."""
    if not isinstance(value, list):
        raise SourceError("SDK returned an invalid array", operation="read")
    return cast(list[object], value)


def number(value: object) -> float:
    """Require finite native numbers; display strings and booleans are ambiguous."""
    if type(value) not in (int, float):
        raise SourceError("SDK returned a nonnumeric native value", operation="read")
    result = float(cast(float | int, value))
    finite(result, "SDK value")
    return result
