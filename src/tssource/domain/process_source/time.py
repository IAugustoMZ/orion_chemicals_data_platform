"""Map declared raw elapsed time to UTC without wall-clock reads or float grids."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_HALF_EVEN, Decimal
from enum import StrEnum

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.validation import finite, utc


class ElapsedUnit(StrEnum):
    """Supported elapsed units have an exact integer-microsecond conversion."""

    SECONDS = "s"
    MILLISECONDS = "ms"
    MICROSECONDS = "us"
    MINUTES = "min"

    @property
    def microseconds(self) -> int:
        """Return the exact scale used for native position calculations."""
        return {
            self.SECONDS: 1_000_000,
            self.MILLISECONDS: 1000,
            self.MICROSECONDS: 1,
            self.MINUTES: 60_000_000,
        }[self]


@dataclass(frozen=True, slots=True)
class TimeWindow:
    """A nonempty half-open UTC interval cannot imply observations outside its bounds."""

    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        """Reject ambiguous, reversed or empty bounds at construction."""
        utc(self.start, "window start")
        utc(self.end, "window end")
        if self.end <= self.start:
            raise SourceError("window end must be after its start")

    @property
    def duration_us(self) -> int:
        """Return exact duration without floating-point total_seconds rounding."""
        delta = self.end - self.start
        return ((delta.days * 86400 + delta.seconds) * 1_000_000) + delta.microseconds


@dataclass(frozen=True, slots=True)
class TimeBasis:
    """Declare the UTC instant corresponding to zero on the raw source clock."""

    origin: datetime
    raw_unit: ElapsedUnit

    def __post_init__(self) -> None:
        """Require both an explicit origin and a supported raw-time unit."""
        utc(self.origin, "time origin")
        if not isinstance(self.raw_unit, ElapsedUnit):
            raise SourceError("unsupported raw elapsed unit")


@dataclass(frozen=True, slots=True)
class SourceInstant:
    """Retain raw elapsed evidence alongside its canonical UTC interpretation."""

    utc: datetime
    raw_value: float | int
    raw_unit: ElapsedUnit

    def __post_init__(self) -> None:
        """Reject invalid timestamps and numeric values before they reach samples."""
        utc(self.utc, "sample instant")
        finite(self.raw_value, "raw elapsed value")
        if not isinstance(self.raw_unit, ElapsedUnit):
            raise SourceError("unsupported raw elapsed unit")


def map_elapsed(value: float | int, basis: TimeBasis) -> SourceInstant:
    """Map finite elapsed time to the nearest microsecond, preserving its original value."""
    finite(value, "raw elapsed value")
    micros = Decimal(str(value)) * basis.raw_unit.microseconds
    try:
        instant = basis.origin + timedelta(
            microseconds=int(micros.to_integral_value(rounding=ROUND_HALF_EVEN))
        )
    except (OverflowError, ValueError) as error:
        raise SourceError("elapsed time exceeds the supported calendar") from error
    return SourceInstant(instant, value, basis.raw_unit)
