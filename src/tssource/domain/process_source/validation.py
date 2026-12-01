"""Small native-value checks keep boundary dataclasses strict and immutable."""

import math
from datetime import datetime, timedelta

from tssource.domain.process_source.errors import SourceError


def text(value: str, label: str) -> None:
    """Require a nonempty identifier without hidden surrounding whitespace."""
    if not isinstance(value, str) or not value or value != value.strip():
        raise SourceError(f"{label} must be nonempty text without surrounding whitespace")


def integer(value: int, label: str, minimum: int = 0, maximum: int | None = None) -> None:
    """Reject bool-as-int and out-of-bounds counts/positions."""
    if type(value) is not int or value < minimum or (maximum is not None and value > maximum):
        raise SourceError(f"{label} must be an integer in its declared bounds")


def finite(value: float | int, label: str) -> None:
    """Reject non-native/nonfinite numbers and boolean numeric impostors."""
    try:
        valid = type(value) in (float, int) and math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        raise SourceError(f"{label} must be a finite native number, not bool")


def utc(value: datetime, label: str) -> None:
    """Require an explicitly aware UTC instant, never an inferred local time."""
    if (
        not isinstance(value, datetime)
        or value.tzinfo is None
        or value.utcoffset() != timedelta(0)
    ):
        raise SourceError(f"{label} must be UTC-aware")


def unique(values: tuple[str, ...], label: str, *, allow_empty: bool = False) -> None:
    """Require an immutable ordered collection of unique nonempty identifiers."""
    if not isinstance(values, tuple) or (not values and not allow_empty):
        raise SourceError(f"{label} must be an immutable nonempty tuple")
    for value in values:
        text(value, label)
    if len(set(values)) != len(values):
        raise SourceError(f"{label} must be unique")


def digest(value: str, label: str) -> None:
    """Require a canonical lowercase SHA-256 identifier, not a filesystem path."""
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(c not in "0123456789abcdef" for c in value)
    ):
        raise SourceError(f"{label} must be a lowercase SHA-256 digest")
