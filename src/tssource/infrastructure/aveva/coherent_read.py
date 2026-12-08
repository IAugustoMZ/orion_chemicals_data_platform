"""Read selected native channels only at an idle solved, unchanged solver instant."""

from tssource.domain.process_source.aveva_capability import AvevaFrame
from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.boundary import VendorCalls
from tssource.infrastructure.aveva.native_values import number, record, sequence


class CoherentReader:
    """Adapt actual solver time/status and one batch of mapped engineering values.

    The owned-session lifecycle must already have verified a seconds-based clock, the
    point units and one-second dt. No interpolation, polling substitute or clipping occurs.
    """

    def __init__(
        self, calls: VendorCalls, owned: str, variables: tuple[str, ...], units: tuple[str, ...]
    ) -> None:
        """Bind a reviewed selection to exactly one explicitly owned session."""
        if not owned.startswith("orion-") or not 1 <= len(variables) <= 32:
            raise SourceError("read requires an owned session and bounded mapped points")
        if len(variables) != len(units) or len(set(variables)) != len(variables):
            raise SourceError("read requires unique points and matching native units")
        self._calls = calls
        self._owned = owned
        self._variables = variables
        self._units = units

    def read(self) -> AvevaFrame:
        """Confirm idle/status, bracket the batch with time reads and reject incoherence."""
        activities = record(self._sim("GetSimulationActivities"))
        if activities.get("isCompiling") is not False or activities.get("isSolving") is not False:
            raise SourceError(
                "physical session is not confirmed idle",
                operation="read",
                category="busy",
                known_state="activity_pending",
            )
        self._require_no_automation(activities)
        status = self._status()
        before = record(self._sim("GetSimulationTimeDetails"))
        raw = self._calls.call(
            "IVariableManager",
            "GetVariableValue",
            self._owned,
            list(self._variables),
            list(self._units),
        )
        values = tuple(number(value) for value in sequence(raw))
        after = record(self._sim("GetSimulationTimeDetails"))
        if before != after or len(values) != len(self._variables) or self._status() != status:
            raise SourceError("physical batch changed time, status or shape", operation="read")
        return AvevaFrame(
            number(before.get("timeVariableValue")),
            number(before.get("dtParameterValue")),
            values,
            status,
        )

    def _sim(self, method: str) -> object:
        """Read only the bound model through the simulation manager."""
        return self._calls.call("ISimulationManager", method, self._owned)

    @staticmethod
    def _require_no_automation(activities: dict[str, object]) -> None:
        """Reject active or unrecognized scenario/optimization execution states."""
        for group in ("optimizationState", "scenariosState"):
            for item in sequence(activities.get(group)):
                if record(item).get("runStatus") not in ("NeverRun", "Stopped"):
                    raise SourceError(
                        "physical automation is not confirmed idle", operation="read"
                    )

    def _status(self) -> tuple[bool, bool, bool]:
        """Require three actual true flags; solved alone can hide unconfirmed inputs."""
        status = sequence(self._sim("GetSimulationStatus"))
        if len(status) != 3 or any(flag is not True for flag in status):
            raise SourceError("physical status is not input/specification/solve complete")
        return (True, True, True)
