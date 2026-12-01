"""Native result metadata separates actual coverage, streamed values and continuation."""

from collections.abc import Iterable
from dataclasses import dataclass

from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import SourceParameter, validate_parameters
from tssource.domain.process_source.model import BackendKind, ContinuationKind, SourceStatus
from tssource.domain.process_source.observation import CleanSample, ProcessLabel
from tssource.domain.process_source.provenance import SourceProvenance
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.time import TimeWindow
from tssource.domain.process_source.validation import digest, integer


@dataclass(frozen=True, slots=True)
class SourceContinuation:
    """Carry native history/cursor/session identifiers, never opaque solver objects."""

    backend: BackendKind
    kind: ContinuationKind
    configuration_hash: str
    position_us: int
    values: tuple[SourceParameter, ...] = ()

    def __post_init__(self) -> None:
        """Keep the state tag explicit while later backend operations verify its contents."""
        if not isinstance(self.backend, BackendKind) or not isinstance(
            self.kind, ContinuationKind
        ):
            raise SourceError("continuation requires declared backend and kind")
        expected = {
            BackendKind.SYNTHETIC: ContinuationKind.NATIVE,
            BackendKind.AVEVA: ContinuationKind.SESSION,
            BackendKind.REPLAY: ContinuationKind.CURSOR,
        }[self.backend]
        if self.kind is not expected:
            raise SourceError("continuation kind does not match its backend")
        digest(self.configuration_hash, "continuation configuration hash")
        integer(self.position_us, "continuation position")
        validate_parameters(self.values)


@dataclass(frozen=True, slots=True)
class SourceResult:
    """Hold bounded result metadata and a native value stream without loading whole captures.

    Producers own per-sample validation and observed counts. Capture readers/writers must
    reconcile consumed rows with this declaration before accepting a completed archive.
    """

    contract: SourceContract
    request: SourceRequest
    provenance: SourceProvenance
    actual: TimeWindow | None
    samples: Iterable[CleanSample]
    sample_count: int
    labels: tuple[ProcessLabel, ...] = ()
    continuation: SourceContinuation | None = None
    status: SourceStatus = SourceStatus.COMPLETE

    def __post_init__(self) -> None:
        """Reject inconsistent coverage/source metadata without consuming a lazy stream."""
        integer(self.sample_count, "result sample count", maximum=2_000_000)
        if self.provenance.requested_backend is not self.request.backend:
            raise SourceError("result provenance does not match requested backend")
        if not isinstance(self.status, SourceStatus) or not isinstance(self.samples, Iterable):
            raise SourceError("result requires a declared status and native iterable")
        if not isinstance(self.labels, tuple) or any(
            not isinstance(label, ProcessLabel) for label in self.labels
        ):
            raise SourceError("result labels must be a separate immutable typed tuple")
        self._coverage()
        if self.continuation is not None and self.continuation.backend is not self.request.backend:
            raise SourceError("continuation belongs to a different backend")

    def _coverage(self) -> None:
        """An empty/short replay cannot masquerade as complete requested generation."""
        window = self.request.window
        if self.actual is None:
            if self.sample_count or self.status is SourceStatus.COMPLETE:
                raise SourceError("empty history cannot report samples or complete coverage")
        elif (
            not isinstance(self.actual, TimeWindow)
            or self.actual.start < window.start
            or self.actual.end > window.end
        ):
            raise SourceError("actual history must lie inside the requested window")
        if self.status is SourceStatus.COMPLETE:
            count = (window.duration_us // self.request.grid_us) * len(self.request.point_ids)
            if self.actual != window or self.sample_count != count:
                raise SourceError("complete result must declare all requested sample positions")
        if (
            self.status is SourceStatus.END_OF_HISTORY
            and self.request.backend is not BackendKind.REPLAY
        ):
            raise SourceError("only replay can report end-of-history")


@dataclass(frozen=True, slots=True)
class CaptureRef:
    """Identify accepted content independently of its local output directory."""

    capture_id: str

    def __post_init__(self) -> None:
        """Require the canonical content identifier promised to later replay."""
        digest(self.capture_id, "capture id")
