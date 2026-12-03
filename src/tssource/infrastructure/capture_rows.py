"""Serialize clean sample rows and separate process labels with strict native type checks."""

from collections.abc import Mapping
from dataclasses import fields

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.observation import CleanSample, ProcessLabel
from tssource.domain.process_source.point import PointDataType, SourcePoint
from tssource.domain.process_source.time import ElapsedUnit, SourceInstant
from tssource.infrastructure import capture_json as js

SAMPLE_FIELDS = (
    "point_id",
    "utc",
    "raw_elapsed",
    "raw_unit",
    "value",
    "unit",
    "data_type",
    "scan_class",
    "expected_interval_seconds",
    "validity",
)


def encode_sample(sample: CleanSample) -> dict[str, object]:
    """Project values only; no private process-event fields can enter the sample schema."""
    point, instant = sample.point, sample.instant
    return {
        "point_id": point.id,
        "utc": js.timestamp(instant.utc),
        "raw_elapsed": instant.raw_value,
        "raw_unit": instant.raw_unit,
        "value": sample.value,
        "unit": point.unit,
        "data_type": point.data_type,
        "scan_class": point.scan_class,
        "expected_interval_seconds": point.expected_interval_seconds,
        "validity": sample.valid,
    }


def decode_sample(value: object, points: Mapping[str, SourcePoint]) -> CleanSample:
    """Reconcile row metadata against its declared point before accepting its typed value."""
    row = js.record(value, SAMPLE_FIELDS)
    point = points.get(js.text(row["point_id"]))
    if point is None:
        raise SourceError("capture sample references an unknown point")
    observed = (
        js.text(row["unit"]),
        js.text(row["data_type"]),
        js.text(row["scan_class"]),
        js.optional_integer(row["expected_interval_seconds"]),
    )
    expected = (
        point.unit,
        point.data_type.value,
        point.scan_class.value,
        point.expected_interval_seconds,
    )
    if observed != expected:
        raise SourceError("capture row metadata conflicts with its declared point")
    raw = row["value"]
    if point.data_type is PointDataType.BOOL:
        native_value: float | int | bool = js.boolean(raw)
    elif point.data_type is PointDataType.INT32:
        native_value = js.integer(raw)
    else:
        native_value = js.number(raw)
    instant = SourceInstant(
        js.instant(row["utc"]),
        js.number(row["raw_elapsed"]),
        ElapsedUnit(js.text(row["raw_unit"])),
    )
    return CleanSample(point, instant, native_value, js.boolean(row["validity"]))


def decode_label(value: object) -> ProcessLabel:
    """Restore private event identity and original application times as separate native data."""
    row = js.record(value, tuple(field.name for field in fields(ProcessLabel)))
    return ProcessLabel(
        js.text(row["id"]),
        tuple(js.text(item) for item in js.array(row["point_ids"])),
        js.text(row["kind"]),
        js.window(row["interval"]),
        js.parameters(row["parameters"]),
        None if row["requested_at"] is None else js.instant(row["requested_at"]),
        None if row["confirmed_at"] is None else js.instant(row["confirmed_at"]),
    )
