"""Clean point metadata retains declared types and original capture policies."""

from dataclasses import dataclass
from enum import StrEnum

from tssource.domain.plant.model import ScanClass
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.validation import finite, text


class PointDataType(StrEnum):
    """Use the plant's existing value vocabulary without framework scalar types."""

    FLOAT64 = "float64"
    INT32 = "int32"
    BOOL = "bool"


@dataclass(frozen=True, slots=True)
class SourcePoint:
    """Describe a source-scoped measurement/control channel without process answers."""

    id: str
    source_variable: str
    role: str
    equipment_id: str
    unit: str
    data_type: PointDataType
    scan_class: ScanClass
    range_min: float | None = None
    range_max: float | None = None
    plant_point_id: str | None = None

    def __post_init__(self) -> None:
        """Validate native metadata while allowing physical ranges to remain unknown."""
        for label, value in (
            ("point id", self.id),
            ("variable", self.source_variable),
            ("role", self.role),
            ("equipment", self.equipment_id),
            ("unit", self.unit),
        ):
            text(value, label)
        if not isinstance(self.data_type, PointDataType) or not isinstance(
            self.scan_class, ScanClass
        ):
            raise SourceError("unsupported point data type or scan class")
        if (self.range_min is None) != (self.range_max is None):
            raise SourceError("engineering range requires both bounds or neither")
        if self.range_min is not None and self.range_max is not None:
            finite(self.range_min, "range minimum")
            finite(self.range_max, "range maximum")
            if self.range_min > self.range_max:
                raise SourceError("engineering range is reversed")
        if self.plant_point_id is not None:
            text(self.plant_point_id, "plant point id")

    @property
    def expected_interval_seconds(self) -> int | None:
        """Derive periodic expectations without inventing lab/exception denominators."""
        return self.scan_class.interval_seconds

    def validate_value(self, value: float | int | bool) -> None:
        """Reject native type/finite-value mismatches without clipping physical excursions."""
        if self.data_type is PointDataType.BOOL:
            if type(value) is not bool:
                raise SourceError("bool point requires a bool value")
        elif self.data_type is PointDataType.INT32:
            if type(value) is not int or not -(2**31) <= value < 2**31:
                raise SourceError("int32 point requires a native signed 32-bit integer")
        else:
            finite(value, "float64 point value")
