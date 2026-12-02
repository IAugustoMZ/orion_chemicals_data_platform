"""Scope SDK operations and initialization waits to one owned fictional model."""

import time

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.boundary import VendorCalls
from tssource.infrastructure.aveva.native_values import record, sequence


class OwnedModelAccess:
    """Keep the target identity and whole-probe deadline explicit at every call site."""

    def __init__(self, calls: VendorCalls, name: str, deadline: float) -> None:
        """Bind a preflighted unique owned identity and an absolute monotonic deadline."""
        if not name.startswith("orion-"):
            raise SourceError("model access requires an owned identity")
        self.calls = calls
        self.name = name
        self.deadline = deadline
        self.pending_name: str | None = None

    def call(self, manager: str, method: str, *args: object, timeout_ms: int = 30000) -> object:
        """Dispatch one operation on this target, bounded by the remaining probe budget."""
        return self.global_call(manager, method, self.name, *args, timeout_ms=timeout_ms)

    def global_call(
        self, manager: str, method: str, *args: object, timeout_ms: int = 30000
    ) -> object:
        """Support fixed inventory/preference operations used only by adapter internals."""
        remaining = int((self.deadline - time.monotonic()) * 1000)
        if remaining <= 0:
            raise SourceError(
                "whole AVEVA probe deadline reached",
                category="timeout",
                known_state="last_confirmed_state",
                corrective_action="inspect the retained owned proof",
            )
        return self.calls.call(manager, method, *args, timeout_ms=min(timeout_ms, remaining))

    def query(self, path: tuple[str, ...], kind: str, fields: tuple[str, ...]) -> object:
        """Query native metadata with this owned identity as the resource root."""
        result = self.global_call(
            "ISimulationManager",
            "Query",
            "Simulation",
            [self.name, *path],
            [{"type": kind, "fields": list(fields)}],
        )
        return record(result).get(kind)

    def idle(self, timeout_seconds: float = 180) -> None:
        """Wait for confirmed idle, then require valid inputs/specification/solve state."""
        deadline = min(self.deadline, time.monotonic() + timeout_seconds)
        while time.monotonic() < deadline:
            activity = record(self.call("ISimulationManager", "GetSimulationActivities"))
            if activity.get("isCompiling") is False and activity.get("isSolving") is False:
                status = sequence(self.call("ISimulationManager", "GetSimulationStatus"))
                if len(status) != 3 or any(value is not True for value in status):
                    raise SourceError("owned model has unconfirmed inputs or an unsolved state")
                return
            time.sleep(0.2)
        raise SourceError(
            "owned initialization did not confirm idle",
            operation="initialize",
            category="timeout",
            known_state="outcome_unknown",
            corrective_action="inspect and stop only the owned execution",
        )
