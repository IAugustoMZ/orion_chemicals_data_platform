"""Check capture boundary failures without substituting fake runs for licensed evidence."""

import time
from dataclasses import asdict
from datetime import UTC, datetime

import pytest

from tssource.domain.plant.model import ScanClass
from tssource.domain.process_source.aveva_capability import AvevaFrame
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.point import PointDataType, SourcePoint
from tssource.infrastructure import capture_json as js
from tssource.infrastructure.aveva.capture_session import CaptureSession
from tssource.infrastructure.aveva.prepared_capture import load_prepared
from tssource.infrastructure.aveva.probe_artifacts import file_digest


def prepared_inputs(tmp_path):
    """Create original minimal metadata to exercise validation, not a physical simulation."""
    folder = tmp_path / "prepared"
    folder.mkdir()
    (folder / "prepared.simx").write_text("<Simulation><Name>orion-test</Name></Simulation>")
    variables = sorted(
        (
            "FC1.PV",
            "FC1.SP",
            "FC1.OP",
            "TC2.PV",
            "TC2.SP",
            "TC2.OP",
            "PC1.PV",
            "PC1.OP",
            "LC1.PV",
            "LC2.PV",
        )
    )
    points = [
        SourcePoint(
            "aveva:g2-deethanizer:" + v,
            v,
            "ideal_measurement",
            v.split(".")[0],
            "fraction",
            PointDataType.FLOAT64,
            ScanClass.ONE_SECOND,
        )
        for v in variables
    ]
    (folder / "bindings.json").write_bytes(
        js.canonical({"schema": 1, "points": [asdict(p) for p in points]})
    )
    metadata = {
        "schema": 1,
        "status": "complete",
        "baseline_name": "orion-initial",
        "restore_count": 2,
        "raw_time_unit": "s",
        "original_unchanged": True,
        "unrelated_sessions_unchanged": True,
        "prepared_sha256": file_digest(folder / "prepared.simx"),
        "baseline_sha256": file_digest(folder / "prepared.simx"),
        "mapping_sha256": file_digest(folder / "bindings.json"),
        "native_frames": [
            {"time_seconds": 0, "dt_seconds": 1, "values": [1.0] * 10, "status": [True] * 3}
        ],
        "runtime": {},
        "loaded_libraries": [],
        "model_sha256": "a" * 64,
        "product_version": "test-only",
    }
    (folder / "prepared.json").write_bytes(js.canonical(metadata))
    return folder


@pytest.mark.parametrize("failure", ["status", "model", "mapping", "clock", "points", "link"])
def test_invalid_preparation_cannot_become_a_capture(tmp_path, failure):
    """Require actual matching completion, identity, native clock and regular paths."""
    folder = prepared_inputs(tmp_path)
    if failure == "model":
        (folder / "prepared.simx").write_bytes(b"changed")
    elif failure == "mapping":
        (folder / "bindings.json").write_bytes(b"{}\n")
    elif failure == "link":
        from tssource.infrastructure.capture_paths import checked

        with pytest.raises(SourceError):
            checked(folder / ".." / "prepared", directory=True)
        return
    else:
        raw = js.document((folder / "prepared.json").read_bytes())
        if failure == "status":
            raw["status"] = "incomplete"
        elif failure == "clock":
            raw["native_frames"][0]["time_seconds"] = 1
        else:
            bindings = js.document((folder / "bindings.json").read_bytes())
            bindings["points"].pop()
            (folder / "bindings.json").write_bytes(js.canonical(bindings))
            raw["mapping_sha256"] = file_digest(folder / "bindings.json")
        (folder / "prepared.json").write_bytes(js.canonical(raw))
    with pytest.raises(SourceError):
        load_prepared(folder)


class StepCalls:
    """Permit only explicitly tested operations on one assigned owned ID."""

    def __init__(self):
        """Use a nonconvergent step and failed inspection by default."""
        self.operations = []

    def call(self, manager, method, *args, timeout_ms=30000):
        """Record the operation without calling any installed runtime."""
        self.operations.append((manager, method, args))
        if method == "RunSingleStep":
            return False
        raise SourceError("fixture inspection unavailable")


def capture_session(tmp_path):
    """Wire the actual adapter with original prepared metadata and an in-memory boundary."""
    prepared = load_prepared(prepared_inputs(tmp_path))
    return CaptureSession(StepCalls(), prepared, tmp_path / "owned", time.monotonic() + 30)


def test_nonconvergence_and_unapproved_setpoint_never_retry(tmp_path):
    """A false step acknowledgement is a failure and arbitrary writes are not dispatched."""
    session = capture_session(tmp_path)
    with pytest.raises(SourceError, match="converge"):
        session.step()
    with pytest.raises(SourceError, match="allowlisted"):
        session.apply("OTHER.SP", 5.0, "K")
    assert len(session.access.calls.operations) == 1


def test_unknown_failed_mutation_retains_owned_identity(tmp_path):
    """No unconfirmed simulation is closed or deleted after inspection fails."""
    session = capture_session(tmp_path)
    assert session.stop_failed()["idle"] is True
    session.import_dispatched = True
    diagnostic = session.stop_failed()
    assert diagnostic["idle"] is False and diagnostic["known_state"] == "outcome_unknown"
    assert diagnostic["owned_target"].startswith("orion-")


def test_busy_read_polls_only_read_checks_and_not_mutations(tmp_path, monkeypatch):
    """A completion/activity race permits a bounded read retry, never another step."""
    session = capture_session(tmp_path)
    expected = AvevaFrame(1.0, 1.0, (1.0,) * 10, (True,) * 3)
    replies = iter([SourceError("busy", category="busy"), expected])

    def read():
        """Produce one observed busy response before a coherent native frame."""
        value = next(replies)
        if isinstance(value, SourceError):
            raise value
        return value

    monkeypatch.setattr(session.access, "idle", lambda **kwargs: None)
    monkeypatch.setattr(session._reader, "read", read)
    assert session.read() == expected
    assert not session.access.calls.operations


def test_incoherent_read_is_not_retried_as_busy(tmp_path, monkeypatch):
    """Only a busy flag is pollable; changed time/status is a failed capture."""
    session = capture_session(tmp_path)

    def read():
        """Raise the same native category as a changed solver frame."""
        raise SourceError("incoherent")

    monkeypatch.setattr(session.access, "idle", lambda **kwargs: None)
    monkeypatch.setattr(session._reader, "read", read)
    with pytest.raises(SourceError, match="incoherent"):
        session.read()


def test_private_metadata_is_native_and_measurements_are_not_projections(tmp_path):
    """Exercise deterministic provenance and private report encoding without vendor assets."""
    from tssource.infrastructure.aveva.capture_evidence import (
        capture_metadata,
        private_document,
        session_record,
    )

    prepared = load_prepared(prepared_inputs(tmp_path))
    contract, provenance = capture_metadata(prepared, datetime(2026, 1, 1, tzinfo=UTC))
    assert len(contract.points) == 10 and provenance.seed is None
    target = tmp_path / "diagnostic.json"
    session = CaptureSession(StepCalls(), prepared, tmp_path / "owned", time.monotonic() + 30)
    private_document(target, session_record(session))
    assert js.document(target.read_bytes())["completed"] is False
    with pytest.raises(FileExistsError):
        private_document(target, {})


def test_each_native_read_wait_is_bounded_by_remaining_budget():
    """Six separate reader requests must not each receive a fresh thirty-second budget."""
    from tssource.infrastructure.aveva.bounded_calls import BoundedCalls

    class Calls:
        """Capture the actual timeout passed to a native boundary."""

        def call(self, manager, method, *args, timeout_ms=30000):
            """Require a short remaining budget without dispatching external work."""
            assert 0 < timeout_ms <= 1000
            return True

    calls = BoundedCalls(Calls(), time.monotonic() + 1)
    assert calls.call("ISimulationManager", "GetSimulationStatus", "orion-test")
    calls.deadline = time.monotonic() - 1
    with pytest.raises(SourceError, match="deadline"):
        calls.call("ISimulationManager", "GetSimulationStatus", "orion-test")
