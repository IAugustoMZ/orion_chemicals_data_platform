"""Implement the capability port for the reviewed owned G2 fictional process."""

from __future__ import annotations

import time
import uuid
from collections import Counter
from collections.abc import Mapping
from pathlib import Path

from tssource.domain.process_source.aveva_capability import AvevaFrame, verify_restoration
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.point import SourcePoint
from tssource.infrastructure.aveva.baseline import create_baseline, restore_baseline
from tssource.infrastructure.aveva.boundary import VendorCalls
from tssource.infrastructure.aveva.coherent_read import CoherentReader
from tssource.infrastructure.aveva.initialization import initialize_g2
from tssource.infrastructure.aveva.inventory import discover_points
from tssource.infrastructure.aveva.model_access import OwnedModelAccess
from tssource.infrastructure.aveva.native_values import record, sequence
from tssource.infrastructure.aveva.owned_model import prepare_owned_model, read_model_xml
from tssource.infrastructure.aveva.probe_artifacts import (
    file_digest,
    verify_read_only_assets,
    write_failure,
    write_probe_artifacts,
)


class SdkSession:
    """Own preparation, instrumentation evidence and one bounded physical execution.

    Original assets are read-only. The only close operation targets the preserved owned
    preparation copy. No failure changes backend or fabricates a frame.
    """

    def __init__(
        self,
        calls: VendorCalls,
        model: Path,
        output: Path,
        runtime: Mapping[str, str],
        deadline: float | None = None,
        read_only_assets: Mapping[Path, str] | None = None,
    ) -> None:
        """Receive native configuration and an explicitly selected external-call boundary."""
        self._model, self._output = model, output
        self._access = OwnedModelAccess(
            calls,
            "orion-" + uuid.uuid4().hex,
            time.monotonic() + 600 if deadline is None else deadline,
        )
        self._metadata: dict[str, object] = {"runtime": dict(runtime)}
        self._points: tuple[SourcePoint, ...] = ()
        self._reader: CoherentReader | None = None
        self._baseline: AvevaFrame | None = None
        self._frames: list[AvevaFrame] = []
        self._original_hash = ""
        self._unrelated: list[object] = []
        self._restores = 0
        self._isolated = False
        self._import_confirmed = False
        self._read_only_assets = dict(read_only_assets or {})

    def prepare(self) -> None:
        """Validate fresh inputs, import once, initialize and establish a durable baseline."""
        if self._output.exists():
            raise SourceError("AVEVA probe requires a fresh output directory")
        read_model_xml(self._model)
        self._output.mkdir(mode=0o700, parents=True)
        access = self._access
        self._unrelated = sequence(access.global_call("ISimulationManager", "GetOpenSimulations"))
        available = sequence(access.global_call("ISimulationManager", "GetAvailableSimulations"))
        if access.name in available:
            raise SourceError("owned preparation identity collided before import")
        target = self._output / f"{access.name}.simx"
        self._original_hash = prepare_owned_model(self._model, target, access.name)
        imported = access.global_call(
            "ISimulationManager", "ImportSim", str(target.resolve()), 180000, timeout_ms=180000
        )
        if imported != access.name:
            raise SourceError("import did not confirm the owned preparation identity")
        self._import_confirmed = True
        models = self._model_inventory()
        self._metadata["initialization_confirmations"] = initialize_g2(access, models)
        self._points = discover_points(access)
        self._verify_clock_and_points()
        preparation = create_baseline(access, self._output)
        self._metadata["owned_preparation"] = preparation
        self._metadata["owned_execution"] = access.name
        self._reader = CoherentReader(
            access.calls,
            access.name,
            tuple(point.source_variable for point in self._points),
            tuple(point.unit for point in self._points),
        )
        self._baseline = self.read()

    def read(self) -> AvevaFrame:
        """Return one coherent native batch; never project a clock from wall time."""
        if self._reader is None:
            raise SourceError("owned physical session is not prepared")
        self._access.idle(timeout_seconds=30)
        frame = self._reader.read()
        self._frames.append(frame)
        return frame

    def step(self) -> None:
        """Advance exactly one configured step; a false solve result is a failure."""
        self._isolated = False
        if self._reader is None:
            raise SourceError("owned physical session is not prepared")
        if self._access.call("ISimulationManager", "RunSingleStep") is not True:
            raise SourceError("owned single step did not converge", operation="step")

    def restore(self) -> None:
        """Restore once and verify selected state before resetting snapshot preferences."""
        self._isolated = False
        if self._reader is None or self._baseline is None:
            raise SourceError("owned physical session has no verified baseline")
        restore_baseline(self._access, self._reader, self._baseline)
        self._restores += 1

    def assert_isolated(self) -> None:
        """Verify original bytes and the pre-existing open-session inventory are unchanged."""
        verify_read_only_assets({self._model: self._original_hash, **self._read_only_assets})
        opened = sequence(self._access.global_call("ISimulationManager", "GetOpenSimulations"))
        unrelated = sorted(str(name) for name in opened if name != self._access.name)
        if unrelated != sorted(str(name) for name in self._unrelated):
            raise SourceError("unrelated open-session inventory changed during probe")
        self._isolated = True

    def export(self) -> str:
        """Publish prepared artifacts only after both physical restores and isolation proof."""
        if self._restores != 2 or not self._isolated or self._baseline is None:
            raise SourceError("physical proof is incomplete; accepted export is forbidden")
        verify_restoration(self._baseline, self.read())
        target = self._output / "prepared.simx"
        self._access.call("ISimulationManager", "ExportSim", str(target.resolve()))
        read_model_xml(target)
        digest = file_digest(target)
        write_probe_artifacts(
            self._output,
            {
                **self._metadata,
                "model_sha256": self._original_hash,
                "prepared_sha256": digest,
                "baseline_sha256": digest,
                "baseline_name": "orion-initial",
                "raw_time_unit": "s",
                "restore_count": self._restores,
                "original_unchanged": True,
                "unrelated_sessions_unchanged": True,
                "role_counts": dict(Counter(point.role for point in self._points)),
                "state_coverage": (
                    "Selected values and clock verified; no universal solver checkpoint claim"
                ),
            },
            self._points,
            tuple(self._frames),
        )
        return digest

    def _model_inventory(self) -> tuple[str, ...]:
        """Count actual model kinds separately from mapped channels and physical sensors."""
        models = sequence(self._access.query((), "model", ("name", "modeltype")))
        names = tuple(str(record(row).get("name")) for row in models)
        if not names or len(names) > 128 or len(set(names)) != len(names):
            raise SourceError(
                "model inventory is empty, duplicated or exceeds probe traversal bounds"
            )
        self._metadata["model_kind_counts"] = dict(
            Counter(str(record(row).get("modeltype")) for row in models)
        )
        self._metadata["product_version"] = self._access.global_call(
            "IHelpersManager", "GetInternalProductVersion"
        )
        self._metadata["loaded_libraries"] = self._access.global_call(
            "ILibraryManager", "GetLibraries"
        )
        return names

    def close_completed(self) -> None:
        """Release only the idle owned probe after its accepted prepared files exist.

        Keeping its exported artifacts permits later capture without leaving an unrelated
        open model that would prevent the global snapshot preferences from being isolated.
        """
        if self._restores != 2 or not self._isolated:
            raise SourceError("cannot close a probe before accepted export and isolation")
        self._access.idle(timeout_seconds=30)
        self._access.call("ISimulationManager", "CloseSimulation", False, 30000)
        opened = sequence(self._access.global_call("ISimulationManager", "GetOpenSimulations"))
        if sorted(map(str, opened)) != sorted(map(str, self._unrelated)):
            raise SourceError("owned probe closure did not preserve unrelated sessions")

    def retain_failure(self, error: SourceError) -> bool:
        """Stop only confirmed/pending owned work after an unknown outcome; never retry it.

        Return whether detaching this automation client is safe after a confirmed idle
        response. The bootstrap reserves 120 seconds for stop, inspection and detach.
        """
        target = self._access.pending_name or self._access.name
        diagnostic: dict[str, object] = {
            "status": "failed",
            "owned_target": target,
            "operation": error.operation,
            "category": error.category,
            "known_state": error.known_state,
            "corrective_action": error.corrective_action,
        }
        idle = not self._import_confirmed
        if self._import_confirmed:
            try:
                calls = self._access.calls
                activity = record(
                    calls.call("ISimulationManager", "GetSimulationActivities", target)
                )
                idle = activity.get("isCompiling") is False and activity.get("isSolving") is False
                if not idle or error.known_state == "outcome_unknown":
                    calls.call("ISimulationManager", "TriggerStopSolve", target)
                    activity = record(
                        calls.call("ISimulationManager", "GetSimulationActivities", target)
                    )
                    idle = (
                        activity.get("isCompiling") is False and activity.get("isSolving") is False
                    )
                else:
                    diagnostic["time"] = calls.call(
                        "ISimulationManager", "GetSimulationTimeDetails", target
                    )
                diagnostic["activities"] = activity
                diagnostic["known_state"] = "owned_idle_confirmed" if idle else "outcome_unknown"
            except SourceError:
                diagnostic["inspection"] = (
                    "owned outcome remains unconfirmed; retain session identity"
                )
                idle = False
        write_failure(self._output, diagnostic)
        return idle

    def _verify_clock_and_points(self) -> None:
        """Confirm source time units, actual variable existence and specification flags."""
        variables = sequence(self._access.query((), "variable", ("name", "vartype", "uom")))
        clock = [record(row) for row in variables if record(row).get("name") == "t"]
        if len(clock) != 1 or clock[0].get("uom") != "s":
            raise SourceError("physical clock does not have verified seconds units")
        paths = [point.source_variable for point in self._points]
        exists = sequence(self._access.call("IVariableManager", "DoesVariableExist", paths))
        if len(exists) != 10 or any(value is not True for value in exists):
            raise SourceError("reviewed physical channel is missing")
        self._metadata["specified_channels"] = {
            path: self._access.call("IVariableManager", "GetVariableSpecification", path)
            for path in paths
        }
