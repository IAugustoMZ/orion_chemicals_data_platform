"""Logical experiment bounds remain stable while execution windows change."""

from dataclasses import dataclass
from datetime import datetime

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import (
    AvevaInputs,
    ReplayInputs,
    SourceInputs,
    SyntheticInputs,
)
from tssource.domain.process_source.model import BackendKind, SourceOperation
from tssource.domain.process_source.time import TimeWindow
from tssource.domain.process_source.validation import integer, unique, utc


@dataclass(frozen=True, slots=True)
class SourceRequest:
    """Carry validated native inputs; capabilities and identities are checked against a source."""

    backend: BackendKind
    origin: datetime
    experiment_end: datetime
    window: TimeWindow
    grid_us: int
    point_ids: tuple[str, ...]
    inputs: SourceInputs
    operation: SourceOperation = SourceOperation.GENERATE

    def __post_init__(self) -> None:
        """Reject malformed windows, units of work and mismatched backend input types."""
        if not isinstance(self.backend, BackendKind) or not isinstance(
            self.operation, SourceOperation
        ):
            raise SourceError("request requires a supported backend and operation")
        utc(self.origin, "experiment origin")
        utc(self.experiment_end, "experiment end")
        experiment = TimeWindow(self.origin, self.experiment_end)
        if not isinstance(self.window, TimeWindow):
            raise SourceError("request window must be a typed UTC interval")
        if self.window.start < self.origin or self.window.end > self.experiment_end:
            raise SourceError("execution window must lie within the logical experiment")
        integer(self.grid_us, "grid microseconds", 1)
        unique(self.point_ids, "requested point ids")
        positions = (
            experiment.duration_us,
            TimeWindow(self.origin, self.window.end).duration_us,
            experiment.duration_us
            - TimeWindow(self.window.start, self.experiment_end).duration_us,
        )
        if any(position % self.grid_us for position in positions):
            raise SourceError("request bounds must be aligned to the origin-anchored grid")
        expected = {
            BackendKind.SYNTHETIC: SyntheticInputs,
            BackendKind.AVEVA: AvevaInputs,
            BackendKind.REPLAY: ReplayInputs,
        }[self.backend]
        if not isinstance(self.inputs, expected):
            raise SourceError("request inputs do not match the selected backend")

    @property
    def experiment_duration_us(self) -> int:
        """Return logical duration independently of the current execution slice."""
        return TimeWindow(self.origin, self.experiment_end).duration_us
