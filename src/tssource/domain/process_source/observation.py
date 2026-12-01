"""Observed clean values and private process explanations use separate native types."""

from dataclasses import dataclass
from datetime import datetime

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import SourceParameter, validate_parameters
from tssource.domain.process_source.point import SourcePoint
from tssource.domain.process_source.time import SourceInstant, TimeWindow
from tssource.domain.process_source.validation import text, unique, utc


@dataclass(frozen=True, slots=True)
class CleanSample:
    """Carry one value and policy without any process-label kind or parameter payload."""

    point: SourcePoint
    instant: SourceInstant
    value: float | int | bool
    valid: bool = True

    def __post_init__(self) -> None:
        """Validate native value types without imposing synthetic ranges on physics."""
        if not isinstance(self.point, SourcePoint) or not isinstance(self.instant, SourceInstant):
            raise SourceError("sample requires typed point and source instant")
        self.point.validate_value(self.value)
        if type(self.valid) is not bool:
            raise SourceError("sample validity must be bool")


@dataclass(frozen=True, slots=True)
class ProcessLabel:
    """Keep legitimate input timing and explanations available only as private truth."""

    id: str
    point_ids: tuple[str, ...]
    kind: str
    interval: TimeWindow
    parameters: tuple[SourceParameter, ...] = ()
    requested_at: datetime | None = None
    confirmed_at: datetime | None = None

    def __post_init__(self) -> None:
        """Reject ambiguous identities, parameters and inconsistent application instants."""
        text(self.id, "process label id")
        text(self.kind, "process kind")
        unique(self.point_ids, "process point ids")
        if not isinstance(self.interval, TimeWindow):
            raise SourceError("process label requires a typed interval")
        validate_parameters(self.parameters)
        for instant in (self.requested_at, self.confirmed_at):
            if instant is not None:
                utc(instant, "process application time")
        if (
            self.requested_at is not None
            and not self.interval.start <= self.requested_at < self.interval.end
        ):
            raise SourceError("requested process application lies outside its interval")
        if self.confirmed_at is not None and (
            self.requested_at is None or self.confirmed_at < self.requested_at
        ):
            raise SourceError("confirmed application requires an earlier requested time")
