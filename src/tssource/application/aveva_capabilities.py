"""Prove a bounded physical step and two baseline restorations through a native port."""

from typing import Protocol

from tssource.domain.process_source.aveva_capability import (
    AvevaFrame,
    AvevaProbeResult,
    verify_restoration,
    verify_step,
)


class AvevaSession(Protocol):
    """Expose only the owned-model actions needed by the capability proof."""

    def prepare(self) -> None:
        """Connect, initialize and inventory the owned copy, then establish its baseline."""
        ...

    def read(self) -> AvevaFrame:
        """Return a coherent solved batch at the actual source time in verified seconds."""
        ...

    def step(self) -> None:
        """Dispatch one bounded step, raising on nonconvergence or unknown outcome."""
        ...

    def restore(self) -> None:
        """Restore the declared baseline; the caller separately verifies actual state."""
        ...

    def assert_isolated(self) -> None:
        """Verify original asset hashes and unrelated session inventory are unchanged."""
        ...

    def export(self) -> str:
        """Publish private prepared artifacts after acceptance; return the model SHA-256."""
        ...


class InspectAveva:
    """Require factual restoration evidence before accepting a physical capability result."""

    def __init__(self, session: AvevaSession) -> None:
        """Inject one explicitly selected physical session; no fallback factory exists."""
        self._session = session

    def run(self) -> AvevaProbeResult:
        """Prove two step/restore cycles and isolation before accepted artifact export."""
        self._session.prepare()
        baseline = self._session.read()
        stepped: list[AvevaFrame] = []
        restored: list[AvevaFrame] = []
        for _ in range(2):
            self._session.step()
            frame = self._session.read()
            verify_step(baseline, frame)
            stepped.append(frame)
            self._session.restore()
            frame = self._session.read()
            verify_restoration(baseline, frame)
            restored.append(frame)
        self._session.assert_isolated()
        return AvevaProbeResult(baseline, tuple(stepped), tuple(restored), self._session.export())
