"""Exercise the current reader against permitted results from the actual licensed probe."""

import copy
import json
from collections import deque
from pathlib import Path

import pytest

from tssource.domain.process_source.aveva_capability import verify_restoration, verify_step
from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.coherent_read import CoherentReader

_OBSERVED = Path(__file__).parent / "fixtures/aveva_observed_frames.json"


class RecordedCalls:
    """Supply actual recorded boundary results while checking the current call sequence."""

    def __init__(self, records):
        """Keep each independent read on its own finite sequence of SDK replies."""
        self.records = deque(copy.deepcopy(records))

    def call(self, manager, method, *args, timeout_ms=30000):
        """Reject unexpected operations and calls to any unowned simulation."""
        assert args[0] == "orion-recorded"
        assert timeout_ms == 30000
        row = self.records.popleft()
        assert (manager, method) == (row["manager"], row["method"])
        return row["result"]


def observed():
    """Read factual results only; the fixture contains no SDK code or model assets."""
    return json.loads(_OBSERVED.read_text(encoding="utf-8"))


def read_group(data, group):
    """Use the production reader with the same reviewed ten-channel selection."""
    calls = RecordedCalls(data[group])
    frame = CoherentReader(
        calls, "orion-recorded", tuple(data["variables"]), tuple(data["units"])
    ).read()
    assert not calls.records
    return frame


@pytest.mark.ac("PBI-005-02:AC2")
def test_actual_step_recording_has_coherent_finite_native_values():
    """A real 0-to-1-second advance remains valid through the current native mapper."""
    data = observed()
    before = read_group(data, "baseline")
    after = read_group(data, "stepped")
    verify_step(before, after)
    assert len(after.values) == 10 and after.values != before.values


def test_actual_ineffective_restore_is_rejected():
    """A recorded true revert acknowledgement cannot turn a stale clock into success."""
    data = observed()
    with pytest.raises(SourceError, match="restore"):
        verify_restoration(read_group(data, "baseline"), read_group(data, "ineffective_restore"))


@pytest.mark.parametrize("failure", ["busy", "clock", "shape", "nonfinite", "scenario"])
def test_incoherent_or_unsolved_batch_cannot_be_accepted(failure):
    """Representative solver/boundary failures never manufacture substitute samples."""
    data = observed()
    replies = data["stepped"]
    if failure == "busy":
        replies[0]["result"]["isSolving"] = True
    elif failure == "clock":
        replies[4]["result"]["timeVariableValue"] = 2.0
    elif failure == "shape":
        replies[3]["result"].pop()
    elif failure == "nonfinite":
        replies[3]["result"][0] = float("nan")
    else:
        replies[0]["result"]["scenariosState"] = [{"runStatus": "Running"}]
    with pytest.raises(SourceError):
        read_group(data, "stepped")
