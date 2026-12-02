"""Native physical-step evidence is accepted only after time, values and solve checks."""

from dataclasses import dataclass

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.validation import finite


@dataclass(frozen=True, slots=True)
class AvevaFrame:
    """One paused solved batch with a verified seconds-based source clock and step."""

    time_seconds: float
    dt_seconds: float
    values: tuple[float, ...]
    status: tuple[bool, bool, bool]

    def __post_init__(self) -> None:
        """Reject nonfinite values and incomplete input/specification/solve status."""
        finite(self.time_seconds, "simulation time")
        finite(self.dt_seconds, "simulation step")
        if self.dt_seconds <= 0 or not self.values:
            raise SourceError("a physical frame needs a positive dt and native values")
        if self.status != (True, True, True):
            raise SourceError("physical input/specification/solve state is not complete")
        for value in self.values:
            finite(value, "physical value")


@dataclass(frozen=True, slots=True)
class AvevaProbeResult:
    """Retain observed probe frames separately from a full physical capture or replay."""

    baseline: AvevaFrame
    stepped: tuple[AvevaFrame, ...]
    restored: tuple[AvevaFrame, ...]
    prepared_sha256: str


def verify_step(before: AvevaFrame, after: AvevaFrame) -> None:
    """Require the frozen one-second output interval within one microsecond."""
    if abs(after.time_seconds - before.time_seconds - 1.0) > 1e-6:
        raise SourceError("physical step did not reach the confirmed one-second grid")
    if abs(after.dt_seconds - 1.0) > 1e-6:
        raise SourceError("physical step parameter is not one second")


def verify_restoration(baseline: AvevaFrame, restored: AvevaFrame) -> None:
    """Compare time/shape exactly and native analog values at the frozen G4 tolerance."""
    if (
        baseline.time_seconds != restored.time_seconds
        or baseline.dt_seconds != restored.dt_seconds
    ):
        raise SourceError("snapshot did not restore the physical clock and step")
    if len(baseline.values) != len(restored.values):
        raise SourceError("snapshot returned an incompatible point set")
    for expected, actual in zip(baseline.values, restored.values, strict=True):
        if abs(expected - actual) > max(1e-6, 1e-6 * max(abs(expected), abs(actual))):
            raise SourceError("snapshot did not restore the selected physical values")
