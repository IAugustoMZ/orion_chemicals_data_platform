"""Collect a frozen physical pilot through a small native owned-session port."""

from datetime import timedelta
from typing import Protocol

from tssource.domain.process_source.aveva_capability import AvevaFrame, verify_step
from tssource.domain.process_source.capabilities import SourceCapabilities, validate_request
from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import AvevaInputs, SourceParameter
from tssource.domain.process_source.model import BackendKind, ContinuationKind, SourceOperation
from tssource.domain.process_source.observation import CleanSample, ProcessLabel
from tssource.domain.process_source.provenance import SourceProvenance
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.result import SourceContinuation, SourceResult
from tssource.domain.process_source.time import TimeWindow, map_elapsed


class AvevaCaptureSession(Protocol):
    """Expose capture actions without capability-export operations or vendor objects."""

    def start(self) -> None:
        """Import a fresh owned copy and confirm the declared dynamic baseline."""
        ...

    def step(self) -> None:
        """Dispatch one bounded single step, raising on failed or unknown completion."""
        ...

    def read(self) -> AvevaFrame:
        """Return mapped values at one idle, solved, bracketed source instant."""
        ...

    def apply(self, variable: str, value: float, unit: str) -> float:
        """Apply an allowlisted setpoint once; confirm readback and return source seconds."""
        ...

    def finish(self) -> None:
        """Confirm original/session isolation before allowing accepted publication."""
        ...


class CaptureAveva:
    """Implement ProcessSource for the one-hour pilot, with labels outside value samples."""

    def __init__(
        self, session: AvevaCaptureSession, contract: SourceContract, provenance: SourceProvenance
    ) -> None:
        """Receive verified prepared metadata and one owned session from bootstrap."""
        self._session, self._contract, self._provenance = session, contract, provenance

    def execute(
        self, request: SourceRequest, continuation: SourceContinuation | None = None
    ) -> SourceResult:
        """Return complete measured rows only after every grid and isolation check passes.

        The fixed pilot fits the approved 3,600-instant batch bound. Failures raise before
        returning a SourceResult, so storage cannot publish a completed partial capture.
        """
        self._validate(request, continuation)
        self._session.start()
        rows: list[CleanSample] = []
        labels: list[ProcessLabel] = []
        previous: AvevaFrame | None = None
        for second in range(3600):
            if previous is not None:
                self._session.step()
            frame = self._session.read()
            if frame.time_seconds != second or frame.dt_seconds != 1.0:
                raise SourceError("physical pilot did not reach the exact requested solved grid")
            if previous is not None:
                verify_step(previous, frame)
            if second in (60, 120):
                labels.append(self._intervene(request, second))
                frame = self._session.read()
                if frame.time_seconds != second or frame.dt_seconds != 1.0:
                    raise SourceError("physical input changed the confirmed sample grid")
            if len(frame.values) != len(self._contract.points):
                raise SourceError("physical pilot returned an incompatible mapped batch")
            instant = map_elapsed(frame.time_seconds, self._contract.time_basis)
            rows.extend(
                CleanSample(point, instant, value)
                for point, value in zip(self._contract.points, frame.values, strict=True)
            )
            previous = frame
        self._session.finish()
        return SourceResult(
            self._contract,
            request,
            self._provenance,
            request.window,
            tuple(rows),
            len(rows),
            tuple(labels),
        )

    def _validate(self, request: SourceRequest, continuation: SourceContinuation | None) -> None:
        """Reject unsupported identities, slices and cadences before any session mutation."""
        capabilities = SourceCapabilities(
            BackendKind.AVEVA, (SourceOperation.CAPTURE,), (1000000,), ContinuationKind.SESSION
        )
        validate_request(request, self._contract, capabilities)
        if (
            continuation is not None
            or request.window != TimeWindow(request.origin, request.experiment_end)
            or request.window.duration_us != 3600000000
            or len(request.point_ids) != 10
            or request.point_ids != tuple(point.id for point in self._contract.points)
            or not isinstance(request.inputs, AvevaInputs)
            or request.inputs.model_id != self._provenance.model_id
            or request.inputs.baseline_id != self._provenance.baseline_id
        ):
            raise SourceError("physical pilot requires its complete reviewed model/grid/baseline")

    def _intervene(self, request: SourceRequest, second: int) -> ProcessLabel:
        """Confirm each input exactly at its requested instant before collecting its sample."""
        variable, value, unit = (
            ("FC1.SP", 15000.0, "kg/h") if second == 60 else ("TC2.SP", 120.0, "C")
        )
        confirmed = self._session.apply(variable, value, unit)
        if confirmed != second:
            raise SourceError("physical intervention did not confirm its requested solver instant")
        start = request.origin + timedelta(seconds=second)
        return ProcessLabel(
            f"aveva-pilot-v1:{variable}:{second}",
            request.point_ids,
            "setpoint_change",
            TimeWindow(start, request.experiment_end),
            (
                SourceParameter("variable", variable),
                SourceParameter("value", value),
                SourceParameter("unit", unit),
                SourceParameter("requested_seconds", second),
                SourceParameter("confirmed_seconds", confirmed),
            ),
            start,
            start,
        )
