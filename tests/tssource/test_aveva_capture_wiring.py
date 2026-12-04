"""Exercise real capture wiring with native fake calls; this is not licensed acceptance."""

import time
from datetime import UTC, datetime

import pytest

from tests.tssource.test_aveva_capture_safety import prepared_inputs
from tssource.bootstrap import run_aveva_capture
from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.prepared_capture import load_prepared


class PilotCalls:
    """Implement the small native test conversation needed by the production adapters."""

    def __init__(self, failure=False):
        """Start with no models, no injected runtime identity and isolated snapshot options."""
        self.identity = {}
        self.opened = []
        self.second = 0
        self.options = {}
        self.changes = {}
        self.failure = failure
        self.disconnected = False

    def call(self, manager, method, *args, timeout_ms=30000):
        """Dispatch only the reviewed model lifecycle, stepping, read and setpoint calls."""
        assert timeout_ms > 0
        if method in ("GetAvailableSimulations", "GetOpenSimulations"):
            return list(self.opened)
        if method == "ImportSim":
            from pathlib import Path

            self.opened = [Path(args[0]).stem]
            return self.opened[0]
        if method == "SetSnapshotSpecialLoadOption":
            old = self.options.get(args[0], False)
            self.options[args[0]] = args[1]
            return old
        if method == "GetSnapshotSpecialLoadOption":
            return self.options[args[0]]
        assert args[0] in self.opened and args[0].startswith("orion-")
        return self._owned(method, args[1:])

    def _owned(self, method, args):
        """Keep fixed test lifecycle operations apart from the native value conversation."""
        if method == "SpecialLoadRevert":
            self.second = 0
            return True
        if method == "RunSingleStep":
            self.second += 1
            return not self.failure
        if method == "CloseSimulation":
            self.opened = []
            return True
        if method == "GetSimulationActivities":
            return {
                "isCompiling": False,
                "isSolving": False,
                "optimizationState": [],
                "scenariosState": [],
            }
        if method == "GetSimulationStatus":
            return [True] * 3
        if method == "GetSimulationTimeDetails":
            return {"timeVariableValue": float(self.second), "dtParameterValue": 1.0}
        return self._variable(method, args)

    def _variable(self, method, args):
        """Return deterministic test-only values and exact explicit-unit input readbacks."""
        if method == "GetVariableSpecification":
            return True
        if method == "SetVariableValue":
            self.changes[args[0]] = args[1]
            return True
        assert method == "GetVariableValue"
        if isinstance(args[0], list):
            return [1.0] * len(args[0])
        return self.changes[args[0]]

    def disconnect(self):
        """Record client detach without accessing an installed SDK."""
        self.disconnected = True


def wire_native_fakes(tmp_path, monkeypatch, failure=False):
    """Keep production source/store adapters while replacing the proprietary call boundary."""
    import tssource.infrastructure.aveva.boundary as boundary
    import tssource.infrastructure.aveva.capture_session as capture
    import tssource.infrastructure.aveva.fingerprints as fingerprints

    folder = prepared_inputs(tmp_path)
    prepared = load_prepared(folder)
    calls = PilotCalls(failure)
    monkeypatch.setattr(boundary, "SdkBoundary", lambda *args: calls)
    monkeypatch.setattr(fingerprints, "probe_fingerprints", lambda *args: ({}, {}))
    monkeypatch.setattr(capture, "discover_points", lambda *args: prepared.points)
    return folder, calls


def test_native_wiring_publishes_two_captures_and_separate_measurement_report(
    tmp_path, monkeypatch
):
    """Prove composition and canonical publication with fake values, not actual physics."""
    folder, calls = wire_native_fakes(tmp_path, monkeypatch)
    report = run_aveva_capture(
        tmp_path, tmp_path, folder, tmp_path / "out", datetime(2026, 1, 1, tzinfo=UTC)
    )
    assert report["repeatability"] == "passed" and report["largest_absolute_difference"] == 0
    assert all(
        row["samples"] == 36000 and sum(row["bytes"].values()) > 0 for row in report["runs"]
    )
    assert (tmp_path / "out/truth/aveva-pilot/report.json").is_file()
    assert calls.disconnected and not calls.opened


def test_native_wiring_failure_retains_diagnostics_without_a_completed_manifest(
    tmp_path, monkeypatch
):
    """The production error path retains evidence while no partial source is accepted."""
    folder, calls = wire_native_fakes(tmp_path, monkeypatch, failure=True)
    with pytest.raises(SourceError, match="pilot failed"):
        run_aveva_capture(
            tmp_path, tmp_path, folder, tmp_path / "out", datetime(2026, 1, 1, tzinfo=UTC)
        )
    assert (tmp_path / "out/truth/aveva-pilot/run-1-failure.json").is_file()
    assert not list((tmp_path / "out").rglob("manifest.json"))
    assert calls.disconnected


def test_expired_read_budget_never_dispatches_an_sdk_call(tmp_path):
    """A depleted whole-pilot budget is visible before more external work starts."""
    from tssource.infrastructure.aveva.capture_session import CaptureSession

    prepared = load_prepared(prepared_inputs(tmp_path))
    session = CaptureSession(PilotCalls(), prepared, tmp_path / "out", time.monotonic() - 1)
    with pytest.raises(SourceError, match="deadline"):
        session.read()
