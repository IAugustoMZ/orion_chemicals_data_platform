"""Exercise physical orchestration without confusing generated fakes with licensed proof."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from tssource.application.aveva_capture import CaptureAveva
from tssource.domain.plant.model import ScanClass
from tssource.domain.process_source.aveva_capability import AvevaFrame
from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import AvevaInputs
from tssource.domain.process_source.model import BackendKind, SourceOperation
from tssource.domain.process_source.point import PointDataType, SourcePoint
from tssource.domain.process_source.provenance import SourceProvenance
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.time import ElapsedUnit, TimeBasis, TimeWindow


class FakePilot:
    """Model deterministic orchestration only; these numbers are not physical evidence."""

    def __init__(self, failure=None):
        """Retain dispatch order and optionally inject an observed step failure."""
        self.second = 0
        self.failure = failure
        self.events = []

    def start(self):
        """Restore a fictional test baseline before producing any rows."""
        self.events.append("start")

    def read(self):
        """Return test-native values including an intentionally large physical excursion."""
        self.events.append(("read", self.second))
        return AvevaFrame(float(self.second), 1.0, (1000000.0,) * 10, (True,) * 3)

    def step(self):
        """Emulate either a single-second advance, stall, rollback or typed SDK timeout."""
        if self.second == 10:
            if self.failure == "timeout":
                raise SourceError("timed out", category="timeout", known_state="outcome_unknown")
            if self.failure == "stall":
                return
            if self.failure == "rollback":
                self.second -= 1
                return
            if self.failure == "incoherent":
                raise SourceError("incoherent read")
        self.second += 1

    def apply(self, variable, value, unit):
        """Record exact approved changes and confirm the currently paused solver instant."""
        self.events.append(("apply", self.second, variable, value, unit))
        return float(self.second)

    def finish(self):
        """Emulate final isolation checks before the result becomes publishable."""
        self.events.append("finish")


def pilot_request():
    """Construct the frozen one-hour source contract in canonical point order."""
    origin = datetime(2026, 1, 1, tzinfo=UTC)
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
    points = tuple(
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
    )
    contract = SourceContract(
        "aveva:g2-deethanizer", points, TimeBasis(origin, ElapsedUnit.SECONDS)
    )
    window = TimeWindow(origin, origin + timedelta(seconds=3600))
    request = SourceRequest(
        BackendKind.AVEVA,
        origin,
        window.end,
        window,
        1000000,
        tuple(p.id for p in points),
        AvevaInputs("g2-deethanizer", "orion-initial"),
        SourceOperation.CAPTURE,
    )
    provenance = SourceProvenance(
        BackendKind.AVEVA,
        BackendKind.AVEVA,
        BackendKind.AVEVA,
        "aveva-pilot-v1",
        "test-only",
        model_id="g2-deethanizer",
        model_hash="a" * 64,
        mapping_hash="b" * 64,
        baseline_id="orion-initial",
        baseline_hash="c" * 64,
    )
    return request, contract, provenance


def test_pilot_grid_and_changes_precede_boundary_samples():
    """Check the use-case schedule without claiming actual physical acceptance."""
    request, contract, provenance = pilot_request()
    session = FakePilot()
    result = CaptureAveva(session, contract, provenance).execute(request)
    samples = tuple(result.samples)
    assert len(samples) == result.sample_count == 36000
    assert samples[0].instant.utc == request.origin
    assert samples[-1].instant.raw_value == 3599
    assert all(sample.value == 1000000 for sample in samples)
    for second, variable, value, unit in (
        (60, "FC1.SP", 15000.0, "kg/h"),
        (120, "TC2.SP", 120.0, "C"),
    ):
        changed = session.events.index(("apply", second, variable, value, unit))
        assert session.events[changed - 1] == session.events[changed + 1] == ("read", second)
    assert len(result.labels) == 2 and session.events[-1] == "finish"
    assert all(label.requested_at == label.confirmed_at for label in result.labels)


@pytest.mark.ac("PBI-005-05:AC3")
@pytest.mark.parametrize("failure", ["stall", "rollback", "timeout", "incoherent"])
def test_failed_pilot_never_returns_a_completed_result(failure):
    """An uncertain mutation is not retried and incomplete rows cannot reach publication."""
    request, contract, provenance = pilot_request()
    session = FakePilot(failure)
    with pytest.raises(SourceError):
        CaptureAveva(session, contract, provenance).execute(request)
    assert "finish" not in session.events


def test_wrong_grid_is_rejected_before_session_mutation():
    """Validate the frozen grid before opening any owned execution."""
    request, contract, provenance = pilot_request()
    session = FakePilot()
    with pytest.raises(SourceError):
        CaptureAveva(session, contract, provenance).execute(replace(request, grid_us=2000000))
    assert not session.events


@pytest.mark.parametrize(("difference", "accepted"), [(0.1, True), (2.0, False)])
def test_repeatability_uses_frozen_numeric_rule_not_hash_equality(difference, accepted):
    """Within-tolerance fresh values pass, while larger changes fail independently."""
    from tssource.domain.process_source.repeatability import compare_physical_runs

    request, contract, provenance = pilot_request()
    original = CaptureAveva(FakePilot(), contract, provenance).execute(request)
    samples = list(original.samples)
    samples[0] = replace(samples[0], value=samples[0].value + difference)
    changed = replace(original, samples=tuple(samples))
    if accepted:
        assert compare_physical_runs(original, changed) == pytest.approx(difference)
    else:
        with pytest.raises(SourceError, match="tolerance"):
            compare_physical_runs(original, changed)


@pytest.mark.parametrize("failure", ["missing", "key", "metadata"])
def test_repeatability_rejects_missing_rows_wrong_keys_and_different_inputs(failure):
    """Analog tolerance never permits another point, time, status or reproduction input."""
    from tssource.domain.process_source.repeatability import compare_physical_runs

    request, contract, provenance = pilot_request()
    original = CaptureAveva(FakePilot(), contract, provenance).execute(request)
    samples = tuple(original.samples)
    changed = replace(original, samples=samples[:-1])
    if failure == "key":
        changed = replace(original, samples=(replace(samples[0], valid=False), *samples[1:]))
    elif failure == "metadata":
        changed = replace(original, provenance=replace(provenance, runtime_version="changed"))
    with pytest.raises(SourceError):
        compare_physical_runs(original, changed)
