"""Execute the frozen capture on a fresh owned copy of verified prepared state."""

import time
import uuid
from pathlib import Path

from tssource.domain.process_source.aveva_capability import AvevaFrame, verify_restoration
from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure import capture_json as js
from tssource.infrastructure.aveva.baseline import restore_baseline
from tssource.infrastructure.aveva.boundary import VendorCalls
from tssource.infrastructure.aveva.bounded_calls import BoundedCalls
from tssource.infrastructure.aveva.coherent_read import CoherentReader
from tssource.infrastructure.aveva.inventory import discover_points
from tssource.infrastructure.aveva.model_access import OwnedModelAccess
from tssource.infrastructure.aveva.native_values import number, record, sequence
from tssource.infrastructure.aveva.owned_model import prepare_owned_model
from tssource.infrastructure.aveva.prepared_capture import PreparedCapture
from tssource.infrastructure.aveva.probe_artifacts import verify_read_only_assets
from tssource.infrastructure.capture_files import publish, stage
from tssource.infrastructure.capture_paths import checked


class CaptureSession:
    """Keep native SDK stepping, explicit units and owned identities outside the use case."""

    def __init__(
        self, calls: VendorCalls, prepared: PreparedCapture, output: Path, deadline: float
    ) -> None:
        """Receive one 1,800-second pilot budget and a fresh private diagnostics directory."""
        self._prepared, self._output = prepared, output
        self.access = OwnedModelAccess(calls, "orion-" + uuid.uuid4().hex, deadline)
        self._read_calls = BoundedCalls(calls, deadline)
        self._reader = CoherentReader(
            self._read_calls,
            self.access.name,
            tuple(p.source_variable for p in prepared.points),
            tuple(p.unit for p in prepared.points),
        )
        self._unrelated: list[object] = []
        self.import_dispatched = False
        self.completed = False
        self.frames: list[AvevaFrame] = []
        self.interventions: list[dict[str, object]] = []
        self._last_progress = -1.0

    def start(self) -> None:
        """Validate hashes, import once and prove a fresh restoration of the named baseline."""
        verify_read_only_assets(self._prepared.assets)
        checked(self._output, directory=True)
        self._output.mkdir(mode=0o700, parents=True, exist_ok=False)
        access = self.access
        self._unrelated = sequence(access.global_call("ISimulationManager", "GetOpenSimulations"))
        available = sequence(access.global_call("ISimulationManager", "GetAvailableSimulations"))
        if access.name in available:
            raise SourceError("owned capture identity collided before import")
        target = self._output / f"{access.name}.simx"
        prepare_owned_model(self._prepared.folder / "prepared.simx", target, access.name)
        self.import_dispatched = True
        imported = access.global_call(
            "ISimulationManager", "ImportSim", str(target.resolve()), 180000, timeout_ms=180000
        )
        if imported != access.name:
            raise SourceError("capture import did not confirm its owned identity")
        access.idle()
        discovered = tuple(sorted(discover_points(access), key=lambda p: p.id))
        if discovered != self._prepared.points:
            raise SourceError("capture channel metadata changed after preparation")
        restore_baseline(access, self._reader, self._prepared.baseline)
        verify_restoration(self._prepared.baseline, self.read())

    def read(self) -> AvevaFrame:
        """Confirm idle and preserve a coherent solved native frame without interpolation."""
        deadline = min(self.access.deadline, time.monotonic() + 30)
        self._read_calls.deadline = deadline
        while time.monotonic() < deadline:
            try:
                frame = self._reader.read()
            except SourceError as error:
                if error.category != "busy":
                    raise
                time.sleep(0.05)
                continue
            self.frames.append(frame)
            self._progress(frame)
            return frame
        raise SourceError(
            "physical read did not confirm idle before its deadline",
            operation="read",
            category="timeout",
            known_state="outcome_unknown",
        )

    def _progress(self, frame: AvevaFrame, *, complete: bool = False) -> None:
        """Expose every five simulated minutes privately without repeating SDK requests."""
        if not complete and (
            frame.time_seconds % 300 != 0 or frame.time_seconds == self._last_progress
        ):
            return
        if not self._output.is_dir():
            return
        payload = {
            "status": "source_complete" if complete else "running",
            "owned_target": self.access.name,
            "confirmed_seconds": frame.time_seconds,
            "dt_seconds": frame.dt_seconds,
            "observed_frames": len(self.frames),
        }
        staged = stage(self._output, (js.canonical(payload),), 2 * 1024 * 1024)
        publish(staged, self._output / "progress.json", replace_diagnostic=True)
        self._last_progress = frame.time_seconds

    def step(self) -> None:
        """Dispatch one step; false solve acknowledgements never supply replacement data."""
        if self.access.call("ISimulationManager", "RunSingleStep") is not True:
            raise SourceError("physical capture step did not converge", operation="step")

    def apply(self, variable: str, value: float, unit: str) -> float:
        """Set only the two frozen inputs with explicit SDK units and verified readback."""
        if (variable, value, unit) not in (("FC1.SP", 15000.0, "kg/h"), ("TC2.SP", 120.0, "C")):
            raise SourceError("physical capture setpoint is not allowlisted")
        before = self.read().time_seconds
        event: dict[str, object] = {
            "variable": variable,
            "value": value,
            "unit": unit,
            "requested_seconds": before,
            "status": "dispatched",
        }
        self.interventions.append(event)
        if self.access.call("IVariableManager", "GetVariableSpecification", variable) is not True:
            raise SourceError("physical setpoint is not a specified input")
        if (
            self.access.call("IVariableManager", "SetVariableValue", variable, value, unit)
            is not True
        ):
            raise SourceError("physical setpoint assignment was not accepted")
        self.access.idle(timeout_seconds=30)
        observed = number(self.access.call("IVariableManager", "GetVariableValue", variable, unit))
        after = self.read().time_seconds
        if before != after or abs(observed - value) > max(1e-6, abs(value) * 1e-6):
            raise SourceError("physical input time or engineering-unit readback was not confirmed")
        event.update({"confirmed_seconds": after, "readback": observed, "status": "confirmed"})
        return after

    def finish(self) -> None:
        """Check asset/session isolation and close only this confirmed idle owned success."""
        verify_read_only_assets(self._prepared.assets)
        opened = sequence(self.access.global_call("ISimulationManager", "GetOpenSimulations"))
        if sorted(str(v) for v in opened if v != self.access.name) != sorted(
            map(str, self._unrelated)
        ):
            raise SourceError("physical capture changed unrelated session inventory")
        self.access.idle(timeout_seconds=30)
        self.access.call("ISimulationManager", "CloseSimulation", False, 30000)
        opened = sequence(self.access.global_call("ISimulationManager", "GetOpenSimulations"))
        if sorted(map(str, opened)) != sorted(map(str, self._unrelated)):
            raise SourceError("owned physical capture did not confirm closed in isolation")
        self.completed = True
        self._progress(self.frames[-1], complete=True)

    def stop_failed(self) -> dict[str, object]:
        """Inspect uncertain import/step outcomes; stop only this owned ID and never retry."""
        diagnostic: dict[str, object] = {"owned_target": self.access.name, "idle": False}
        if not self.import_dispatched:
            return {**diagnostic, "idle": True}
        calls = self.access.calls
        try:
            activity = record(
                calls.call("ISimulationManager", "GetSimulationActivities", self.access.name)
            )
            if activity.get("isCompiling") is not False or activity.get("isSolving") is not False:
                calls.call("ISimulationManager", "TriggerStopSolve", self.access.name)
            cleanup = OwnedModelAccess(calls, self.access.name, time.monotonic() + 60)
            cleanup.idle(timeout_seconds=30)
            diagnostic["idle"] = True
        except SourceError:
            diagnostic["known_state"] = "outcome_unknown"
        return diagnostic
