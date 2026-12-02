"""Create and restore a durable named baseline on owned copies only."""

import time
import uuid
from pathlib import Path

from tssource.domain.process_source.aveva_capability import AvevaFrame, verify_restoration
from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.coherent_read import CoherentReader
from tssource.infrastructure.aveva.model_access import OwnedModelAccess
from tssource.infrastructure.aveva.native_values import record, sequence
from tssource.infrastructure.aveva.owned_model import prepare_owned_model
from tssource.infrastructure.aveva.snapshot_name import name_owned_snapshot

_SNAPSHOTS = "ISnapshotManager"
_OPTIONS = (
    "Parameters",
    "Specifications",
    "SpecifiedValues",
    "CalculatedValues",
    "StateValues",
    "LoadHistory",
    "InvariantData",
)


def create_baseline(access: OwnedModelAccess, folder: Path) -> str:
    """Make the snapshot name durable in a private export, then reload under a fresh ID.

    Return the preparation identity; ``access`` then targets the verified execution copy.
    Close only the owned preparation session after its private export has been preserved.
    """
    before = _snapshots(access)
    access.call(_SNAPSHOTS, "CreateSnapshotWithHistory")
    created = [name for name in _snapshots(access) if name not in before]
    if len(created) != 1:
        raise SourceError("could not identify exactly one new dynamic baseline")
    unnamed = folder / "unnamed-baseline.simx"
    access.call("ISimulationManager", "ExportSim", str(unnamed.resolve()))
    named = folder / "named-baseline.simx"
    name_owned_snapshot(unnamed, named, created[0])
    preparation = access.name
    execution = "orion-" + uuid.uuid4().hex
    available = sequence(access.global_call("ISimulationManager", "GetAvailableSimulations"))
    if execution in available:
        raise SourceError("owned execution identity collided before import")
    target = folder / f"{execution}.simx"
    prepare_owned_model(named, target, execution)
    access.call("ISimulationManager", "CloseSimulation", False, 30000)
    opened = sequence(access.global_call("ISimulationManager", "GetOpenSimulations"))
    if preparation in opened:
        raise SourceError("owned preparation session did not confirm closed")
    access.pending_name = execution
    imported = access.global_call(
        "ISimulationManager", "ImportSim", str(target.resolve()), 180000, timeout_ms=180000
    )
    if imported != execution:
        raise SourceError("import did not confirm the owned execution identity")
    access.name = execution
    access.pending_name = None
    access.idle()
    if _snapshots(access).get("orion-initial") != "Dynamics":
        raise SourceError("declared dynamic baseline was not preserved by import")
    return preparation


def restore_baseline(
    access: OwnedModelAccess, reader: CoherentReader, initial: AvevaFrame
) -> None:
    """Load required state/history, verify real restoration, then restore each preference."""
    opened = sequence(access.global_call("ISimulationManager", "GetOpenSimulations"))
    if any(name != access.name for name in opened):
        raise SourceError("snapshot preference changes require no unrelated open sessions")
    previous: dict[str, bool] = {}
    try:
        for option in _OPTIONS:
            old = access.global_call(_SNAPSHOTS, "SetSnapshotSpecialLoadOption", option, True)
            if type(old) is not bool:
                raise SourceError("snapshot preference did not return its previous state")
            previous[option] = old
            if access.global_call(_SNAPSHOTS, "GetSnapshotSpecialLoadOption", option) is not True:
                raise SourceError("snapshot load preference did not confirm enabled")
        access.call(_SNAPSHOTS, "SpecialLoadRevert", "orion-initial", 30000)
        _observe_restore(access, reader, initial)
    finally:
        for option, value in previous.items():
            access.global_call(_SNAPSHOTS, "SetSnapshotSpecialLoadOption", option, value)
            if access.global_call(_SNAPSHOTS, "GetSnapshotSpecialLoadOption", option) is not value:
                raise SourceError("snapshot preference restoration did not confirm")


def _observe_restore(
    access: OwnedModelAccess, reader: CoherentReader, initial: AvevaFrame
) -> None:
    """Observe one dispatched restoration without retrying it after an acknowledgement."""
    deadline = min(access.deadline, time.monotonic() + 30)
    while time.monotonic() < deadline:
        details = record(access.call("ISimulationManager", "GetSimulationTimeDetails"))
        if details.get("timeVariableValue") == initial.time_seconds:
            access.idle(timeout_seconds=max(0.001, deadline - time.monotonic()))
            verify_restoration(initial, reader.read())
            return
        time.sleep(0.2)
    raise SourceError(
        "snapshot did not restore confirmed time",
        category="timeout",
        known_state="outcome_unknown",
        corrective_action="inspect the retained snapshot before any mutation retry",
    )


def _snapshots(access: OwnedModelAccess) -> dict[str, object]:
    """Read exact native names/modes instead of trusting a rename acknowledgement."""
    snapshots = sequence(access.call(_SNAPSHOTS, "GetAllSnapshots"))
    return {str(record(row).get("name")): record(row).get("mode") for row in snapshots}
