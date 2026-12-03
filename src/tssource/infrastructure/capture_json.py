"""Strict canonical JSON primitives for the private schema-1 capture boundary."""

import json
import math
from dataclasses import asdict, is_dataclass
from datetime import UTC, datetime
from typing import cast

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import NativeValue, SourceParameter
from tssource.domain.process_source.time import TimeWindow


def timestamp(value: datetime) -> str:
    """Write explicitly UTC timestamps with the approved six fractional digits and Z."""
    return value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _default(value: object) -> object:
    """Map only owned native dataclasses/datetimes; refuse arbitrary serializer hooks."""
    if isinstance(value, datetime):
        return timestamp(value)
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    raise SourceError("capture contains a value outside the native schema")


def canonical(value: object) -> bytes:
    """Return stable UTF-8/LF bytes without whitespace, nonfinite numbers or path inputs."""
    try:
        return (
            json.dumps(
                value,
                default=_default,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
    except (ValueError, TypeError, OverflowError, RecursionError) as error:
        raise SourceError("capture value cannot be encoded as canonical native JSON") from error


def _pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate keys rather than letting the final occurrence hide earlier data."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise SourceError("capture JSON contains duplicate object keys")
        result[key] = value
    return result


def _constant(value: str) -> object:
    """Reject nonstandard JSON NaN/Infinity before constructing any domain value."""
    raise SourceError("capture JSON contains a nonfinite numeric constant")


def document(data: bytes) -> object:
    """Decode one canonical document, rejecting malformed encoding and ambiguous objects."""
    try:
        result: object = json.loads(data, object_pairs_hook=_pairs, parse_constant=_constant)
        if data != canonical(result):
            raise SourceError("capture JSON is not in its canonical UTF-8/LF representation")
        return result
    except (ValueError, UnicodeError, RecursionError) as error:
        raise SourceError("capture JSON is malformed") from error


def record(value: object, names: tuple[str, ...]) -> dict[str, object]:
    """Require exactly the approved fields, including nullable fields, without extensions."""
    if not isinstance(value, dict) or set(value) != set(names):
        raise SourceError("capture object fields do not match schema 1")
    return cast(dict[str, object], value)


def array(value: object) -> list[object]:
    """Require a native JSON array before decoding typed metadata or parameters."""
    if not isinstance(value, list):
        raise SourceError("capture field requires an array")
    return cast(list[object], value)


def text(value: object) -> str:
    """Reject numeric/coerced text and leave domain-specific constraints to value objects."""
    if not isinstance(value, str):
        raise SourceError("capture field requires text")
    return value


def integer(value: object) -> int:
    """Preserve native integers and reject bool-as-int metadata."""
    if type(value) is not int:
        raise SourceError("capture field requires an integer")
    return value


def number(value: object) -> float | int:
    """Preserve native numeric representation while rejecting booleans and nonfinite values."""
    if type(value) not in (int, float):
        raise SourceError("capture field requires a finite native number")
    result = cast(float | int, value)
    try:
        if not math.isfinite(result):
            raise SourceError("capture field requires a finite native number")
    except OverflowError as error:
        raise SourceError("capture number exceeds the native numeric range") from error
    return result


def boolean(value: object) -> bool:
    """Require real booleans without treating integers as validity/alarm flags."""
    if type(value) is not bool:
        raise SourceError("capture field requires a boolean")
    return value


def instant(value: object) -> datetime:
    """Read only canonical UTC timestamps, never infer a local offset or clock format."""
    raw = text(value)
    try:
        result = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as error:
        raise SourceError("capture timestamp is invalid") from error
    if result.tzinfo is None or timestamp(result) != raw:
        raise SourceError("capture timestamp must use canonical UTC microseconds")
    return result


def native(value: object) -> NativeValue:
    """Restore immutable parameter tuples without accepting objects or executable payloads."""
    if isinstance(value, list):
        return tuple(native(item) for item in value)
    if value is None or type(value) in (str, int, float, bool):
        return cast(NativeValue, value)
    raise SourceError("capture parameter is not immutable native data")


def parameters(value: object) -> tuple[SourceParameter, ...]:
    """Decode named reproducibility inputs through their existing domain validation."""
    rows = (record(row, ("name", "value")) for row in array(value))
    return tuple(SourceParameter(text(row["name"]), native(row["value"])) for row in rows)


def window(value: object) -> TimeWindow:
    """Decode an explicit nonempty UTC interval through the shared native time contract."""
    row = record(value, ("start", "end"))
    return TimeWindow(instant(row["start"]), instant(row["end"]))


def optional_text(value: object) -> str | None:
    """Preserve explicit nulls rather than inventing missing version/hash metadata."""
    return None if value is None else text(value)


def optional_integer(value: object) -> int | None:
    """Keep nullable scan expectations and physical-source seeds distinct from zero."""
    return None if value is None else integer(value)


def optional_number(value: object) -> float | None:
    """Retain finite numeric range metadata, including its original integer representation."""
    return None if value is None else number(value)
