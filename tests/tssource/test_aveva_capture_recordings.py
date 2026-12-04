"""Regress the current physical pipeline against permitted completed licensed observations."""

import json
from collections import deque
from pathlib import Path

import pytest

from tssource.application.aveva_capture import CaptureAveva
from tssource.domain.process_source.aveva_capability import AvevaFrame
from tssource.domain.process_source.repeatability import compare_physical_runs
from tssource.infrastructure.aveva.capture_evidence import capture_code_digest
from tssource.infrastructure.capture_contract_codec import decode_contract
from tssource.infrastructure.capture_provenance_codec import decode_provenance
from tssource.infrastructure.capture_request_codec import decode_request


def recorded_pilot():
    """Load actual permitted results; a missing file cannot be counted as a skipped pass."""
    path = Path(__file__).parent / "fixtures/aveva_observed_pilot.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["physical_acceptance"] == "passed"
    assert data["capture_adapter_sha256"] == capture_code_digest()
    for index, run in enumerate(data["runs"], 1):
        recording = path.with_name(f"aveva_observed_pilot_run_{index}.json")
        run.update(json.loads(recording.read_text(encoding="utf-8")))
    return data


class RecordedPilot:
    """Retain the production port's actual native read and input-confirmation sequence."""

    def __init__(self, run):
        """Use only real recorded values, without a fabricated numerical model."""
        self.frames = deque(
            AvevaFrame(
                row["time_seconds"], row["dt_seconds"], tuple(row["values"]), tuple(row["status"])
            )
            for row in run["frames"]
        )
        self.changes = deque(run["interventions"])

    def start(self):
        """Consume the production adapter's initial verified baseline observation."""
        assert self.frames.popleft().time_seconds == 0

    def read(self):
        """Return the next actual coherent batch in production order."""
        return self.frames.popleft()

    def step(self):
        """The succeeding recorded read establishes advance; dispatch has no invented result."""

    def apply(self, variable, value, unit):
        """Check actual assignment/readback evidence and consume its bracketing reads."""
        change = self.changes.popleft()
        assert (variable, value, unit) == (change["variable"], change["value"], change["unit"])
        before, after = self.frames.popleft(), self.frames.popleft()
        assert before.time_seconds == change["requested_seconds"]
        assert after.time_seconds == change["confirmed_seconds"]
        assert change["status"] == "confirmed"
        assert change["readback"] == pytest.approx(value, rel=1e-6, abs=1e-6)
        return change["confirmed_seconds"]

    def finish(self):
        """Accept only a complete consumed trace, never a partial recorded hour."""
        assert not self.frames and not self.changes


def replay_observations(data, index):
    """Run the current use case over the actual native port observations."""
    return CaptureAveva(
        RecordedPilot(data["runs"][index]),
        decode_contract(data["contract"]),
        decode_provenance(data["provenance"]),
    ).execute(decode_request(data["request"]))


@pytest.mark.ac("PBI-005-05:AC1")
@pytest.mark.ac("PBI-005-05:AC2")
def test_recorded_actual_hour_has_exact_grid_and_confirmed_overlapping_inputs():
    """Current orchestration preserves the actual accepted hour and each confirmed input."""
    result = replay_observations(recorded_pilot(), 0)
    samples = tuple(result.samples)
    assert result.sample_count == len(samples) == 36000
    assert len({(s.point.id, s.instant.utc) for s in samples}) == 36000
    assert samples[0].instant.raw_value == 0 and samples[-1].instant.raw_value == 3599
    assert len(result.labels) == 2
    assert (
        result.labels[0].interval.start
        < result.labels[1].interval.start
        < result.labels[0].interval.end
    )
    assert all(label.requested_at == label.confirmed_at for label in result.labels)


@pytest.mark.ac("PBI-005-05:AC4")
@pytest.mark.ac("PBI-005-05:AC5")
def test_recorded_two_actual_runs_meet_frozen_protocol_with_measured_inputs():
    """Rerun tolerances stay fixed and factual measurements remain separate from projections."""
    data = recorded_pilot()
    first, second = (replay_observations(data, index) for index in (0, 1))
    difference = compare_physical_runs(first, second)
    assert difference == pytest.approx(data["largest_absolute_difference"])
    for run in data["runs"]:
        assert run["samples"] == 36000 and run["simulated_seconds"] == 3600
        assert run["elapsed_seconds"] > 0 and sum(run["bytes"].values()) > 0
    assert first.provenance.model_hash and first.provenance.mapping_hash
    assert first.provenance.baseline_hash and first.provenance.versions


@pytest.mark.ac("PBI-005-05:AC6")
@pytest.mark.ac("PBI-005-05:AC7")
def test_recorded_native_physical_values_and_policies_are_preserved():
    """Actual pressure excursions are not clipped to the synthetic 1,500-kPa profile range."""
    result = replay_observations(recorded_pilot(), 0)
    pressure = [s.value for s in result.samples if s.point.source_variable == "PC1.PV"]
    assert pressure and max(pressure) > 1500
    assert all(p.expected_interval_seconds == 1 for p in result.contract.points)
    assert all(s.point in result.contract.points and s.valid for s in result.samples)
    assert result.provenance.origin_backend.value == "aveva" and result.provenance.seed is None
