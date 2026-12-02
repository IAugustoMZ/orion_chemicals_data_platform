"""Orchestration smoke using observed frames; this fake never claims live SDK execution."""

import json
from pathlib import Path

import pytest

from tssource.application.aveva_capabilities import InspectAveva
from tssource.domain.process_source.aveva_capability import AvevaFrame
from tssource.domain.process_source.errors import SourceError


class ObservedSession:
    """Test publication ordering independently of SDK task/runtime mechanics."""

    def __init__(self, bad_restore=False):
        """Load actual baseline/step values for a short application-level smoke."""
        path = Path(__file__).parent / "fixtures/aveva_observed_restoration.json"
        self.data = json.loads(path.read_text(encoding="utf-8"))
        self.stage = "baseline"
        self.restores = 0
        self.bad_restore = bad_restore
        self.exported = False

    def prepare(self):
        """Return native metadata without claiming that a simulator was opened here."""

    def read(self):
        """Read the selected stage of the observed factual frames."""
        raw = self.data["baseline"]
        if self.stage == "stepped":
            raw = self.data["runs"][0]["stepped"]
        elif self.stage == "restored":
            raw = self.data["runs"][self.restores - 1]["restored"]
        return AvevaFrame(
            raw["time"]["timeVariableValue"],
            raw["time"]["dtParameterValue"],
            tuple(raw["values"]),
            tuple(raw["status"]),
        )

    def step(self):
        """Move the application double to the real observed post-step values."""
        self.stage = "stepped"

    def restore(self):
        """Optionally reproduce the observed acknowledgement-without-restore failure."""
        self.restores += 1
        if not self.bad_restore:
            self.stage = "restored"

    def assert_isolated(self):
        """Require completion before checking the original/session isolation boundary."""
        assert self.restores == 2

    def export(self):
        """Record whether the accepted result reaches the artifact publication boundary."""
        self.exported = True
        return "a" * 64


@pytest.mark.ac("PBI-005-02:AC4")
def test_two_restores_precede_accepted_export():
    """The use case requires both actual-time restoration checks before publication."""
    session = ObservedSession()
    result = InspectAveva(session).run()
    assert session.exported and session.restores == 2
    assert len(result.restored) == 2
    assert all(frame.time_seconds == 0 and len(frame.values) == 10 for frame in result.restored)


def test_failed_restore_prevents_accepted_export():
    """A failed physical condition cannot be replaced by another backend or a complete report."""
    session = ObservedSession(bad_restore=True)
    with pytest.raises(SourceError, match="restore"):
        InspectAveva(session).run()
    assert not session.exported
