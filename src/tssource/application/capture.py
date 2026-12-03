"""Write original source captures and replay only fully verified native stored observations."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace

from tssource.application.process_source import CaptureStore
from tssource.domain.process_source.capabilities import SourceCapabilities, validate_request
from tssource.domain.process_source.contract import HistoryKind, SourceLimits
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import ReplayInputs
from tssource.domain.process_source.model import (
    BackendKind,
    ContinuationKind,
    SourceOperation,
    SourceStatus,
)
from tssource.domain.process_source.observation import CleanSample, ProcessLabel
from tssource.domain.process_source.replay_cursor import cursor, offset_us, validate_cursor
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.result import CaptureRef, SourceContinuation, SourceResult
from tssource.domain.process_source.time import TimeWindow


class WriteCapture:
    """Depend on a native storage port; only bootstrap knows the private destination path."""

    def __init__(self, store: CaptureStore) -> None:
        """Receive an explicitly configured store without constructing an I/O adapter."""
        self._store = store

    def execute(self, result: SourceResult) -> CaptureRef:
        """Publish complete original-source data and return its verified content reference."""
        return self._store.commit(result)


@dataclass(frozen=True, slots=True)
class _ReplaySamples(Iterable[CleanSample]):
    """Project original typed rows without changing units, raw time, quality or scan policy."""

    original: Iterable[CleanSample]
    actual: TimeWindow
    points: tuple[str, ...]

    def __iter__(self) -> Iterator[CleanSample]:
        """Consume the bounded verified stream and retain canonical ordering of selected rows."""
        selected = set(self.points)
        for sample in self.original:
            if (
                self.actual.start <= sample.instant.utc < self.actual.end
                and sample.point.id in selected
            ):
                yield sample


class ReplayCapture:
    """Implement ProcessSource by reading an immutable accepted capture, never rerunning it."""

    def __init__(self, store: CaptureStore) -> None:
        """Receive a read-capable port with no generator, vendor or filesystem dependency."""
        self._store = store

    def execute(
        self,
        request: SourceRequest,
        continuation: SourceContinuation | None = None,
    ) -> SourceResult:
        """Return only actual history and original provenance with separately emitted labels."""
        if (
            request.backend is not BackendKind.REPLAY
            or not isinstance(request.inputs, ReplayInputs)
            or request.operation is not SourceOperation.REPLAY
        ):
            raise SourceError("replay requires explicit replay inputs and operation")
        capture_id = request.inputs.capture_id
        validate_cursor(request, capture_id, continuation)
        contract, stored = self._store.read(CaptureRef(capture_id))
        if (
            stored.actual is None
            or stored.status is not SourceStatus.COMPLETE
            or stored.contract != contract
        ):
            raise SourceError("replay requires a verified completed source capture")
        contract = replace(
            contract,
            points=tuple(
                point for point in contract.points if point.id in stored.request.point_ids
            ),
            limits=SourceLimits(),
            history_kind=HistoryKind.RECORDED,
            available_history=stored.actual,
        )
        capabilities = SourceCapabilities(
            BackendKind.REPLAY,
            (SourceOperation.REPLAY,),
            (stored.request.grid_us,),
            ContinuationKind.CURSOR,
        )
        validate_request(request, contract, capabilities)
        actual = _intersection(request.window, stored.actual)
        provenance = replace(
            stored.provenance,
            requested_backend=BackendKind.REPLAY,
            effective_backend=BackendKind.REPLAY,
            capture_id=capture_id,
        )
        samples: Iterable[CleanSample] = ()
        labels: tuple[ProcessLabel, ...] = ()
        count = 0
        position = request.window.start
        if actual is not None:
            samples = _ReplaySamples(stored.samples, actual, request.point_ids)
            labels = tuple(
                label
                for label in stored.labels
                if actual.start <= label.interval.start < actual.end
            )
            count = actual.duration_us // request.grid_us * len(request.point_ids)
            position = actual.end
        status = SourceStatus.COMPLETE if actual == request.window else SourceStatus.END_OF_HISTORY
        return SourceResult(
            contract,
            request,
            provenance,
            actual,
            samples,
            count,
            labels,
            cursor(request, capture_id, offset_us(request.origin, position)),
            status,
        )


def _intersection(requested: TimeWindow, recorded: TimeWindow) -> TimeWindow | None:
    """Do not invent coverage before or after the capture's known half-open interval."""
    start, end = max(requested.start, recorded.start), min(requested.end, recorded.end)
    return None if start >= end else TimeWindow(start, end)
