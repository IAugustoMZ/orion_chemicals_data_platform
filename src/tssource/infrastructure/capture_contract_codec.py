"""Map source declarations to and from closed native capture schema-1 metadata."""

from dataclasses import asdict, fields

from tssource.domain.plant.model import ScanClass
from tssource.domain.process_source.contract import HistoryKind, SourceContract, SourceLimits
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.point import PointDataType, SourcePoint
from tssource.domain.process_source.time import ElapsedUnit, TimeBasis
from tssource.infrastructure import capture_json as js


def encode_contract(contract: SourceContract) -> dict[str, object]:
    """Keep original policy expectations explicit and source points in canonical ID order."""
    result: dict[str, object] = asdict(contract)
    result["points"] = [
        {**asdict(point), "expected_interval_seconds": point.expected_interval_seconds}
        for point in sorted(contract.points, key=lambda p: p.id)
    ]
    return result


def decode_point(value: object) -> SourcePoint:
    """Validate all native metadata and reconcile the redundant declared scan expectation."""
    row = js.record(
        value, tuple(field.name for field in fields(SourcePoint)) + ("expected_interval_seconds",)
    )
    point = SourcePoint(
        js.text(row["id"]),
        js.text(row["source_variable"]),
        js.text(row["role"]),
        js.text(row["equipment_id"]),
        js.text(row["unit"]),
        PointDataType(js.text(row["data_type"])),
        ScanClass(js.text(row["scan_class"])),
        js.optional_number(row["range_min"]),
        js.optional_number(row["range_max"]),
        js.optional_text(row["plant_point_id"]),
    )
    if js.optional_integer(row["expected_interval_seconds"]) != point.expected_interval_seconds:
        raise SourceError("capture point expectation conflicts with its original scan policy")
    return point


def decode_contract(value: object) -> SourceContract:
    """Rebuild a complete source declaration, never supplying defaults for missing fields."""
    row = js.record(value, tuple(field.name for field in fields(SourceContract)))
    basis = js.record(row["time_basis"], ("origin", "raw_unit"))
    limits = js.record(row["limits"], tuple(field.name for field in fields(SourceLimits)))
    contract = SourceContract(
        js.text(row["source_id"]),
        tuple(decode_point(p) for p in js.array(row["points"])),
        TimeBasis(js.instant(basis["origin"]), ElapsedUnit(js.text(basis["raw_unit"]))),
        owner=js.text(row["owner"]),
        interface=js.text(row["interface"]),
        interface_version=js.integer(row["interface_version"]),
        limits=SourceLimits(**{key: js.integer(item) for key, item in limits.items()}),
        history_kind=HistoryKind(js.text(row["history_kind"])),
        available_history=None
        if row["available_history"] is None
        else js.window(row["available_history"]),
    )
    if tuple(p.id for p in contract.points) != tuple(sorted(p.id for p in contract.points)):
        raise SourceError("capture contract points are not in canonical order")
    return contract
