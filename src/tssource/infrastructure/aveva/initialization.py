"""Initialize the reviewed G2 process without inventing or retuning engineering values."""

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.model_access import OwnedModelAccess
from tssource.infrastructure.aveva.native_values import number, record, sequence

_CONFIRMABLE = frozenset(
    {
        "XV3.Cv",
        "Refrigerant.P",
        "SNK7.P",
        "Btms.P",
        "XV1.Cv",
        "DeC2Feed.T",
        "XV5.Cv",
        "OVHD.P",
        "DRAIN.P",
        "P1.Qref",
        "P1.Headref",
        "Steam.P",
        "Condensate.P",
        "XV7.Cv",
        "XV4.Cv",
        "XV2.Cv",
        "ST1.Cv",
        "XV8.Cv",
    }
)


def initialize_g2(access: OwnedModelAccess, models: tuple[str, ...]) -> list[dict[str, object]]:
    """Follow the approved mode sequence; confirm only observed required existing values."""
    access.call("ISnapshotManager", "RevertSnapshot", "Pro 1", 180000, timeout_ms=180000)
    access.idle()
    confirmations: list[dict[str, object]] = []
    for mode in ("Process", "FluidFlow", "Dynamics"):
        access.call("ISimulationManager", "UpdateSimulationMode", mode, 180000, timeout_ms=180000)
        status = sequence(access.call("ISimulationManager", "GetSimulationStatus"))
        if status and status[0] is False:
            confirmations.extend(_confirm_required(access, models))
        if mode != "Dynamics":
            access.call("ISimulationManager", "TriggerManualSolve", 180000, timeout_ms=180000)
        access.idle()
        if access.call("ISimulationManager", "GetSimulationMode") != mode:
            raise SourceError("owned model did not enter the requested simulation mode")
    parameters = sequence(access.query((), "parameter", ("name", "paramtype", "uom")))
    dt = [record(item) for item in parameters if record(item).get("name") == "dt"]
    if len(dt) != 1 or dt[0].get("uom") != "s":
        raise SourceError("dynamic step parameter does not have verified seconds units")
    if access.call("IParameterManager", "UpdateParameterValue", "dt", 1.0) is not True:
        raise SourceError("could not set the owned dynamic step")
    if number(access.call("IParameterManager", "ReadParameterValue", "dt")) != 1.0:
        raise SourceError("owned dynamic step did not confirm one second")
    return confirmations


def _confirm_required(
    access: OwnedModelAccess, models: tuple[str, ...]
) -> list[dict[str, object]]:
    """Preflight every newly required field before confirming its unchanged native value."""
    required: list[tuple[str, str]] = []
    fields = ("name", "isvalueconfirmationrequired", "internalunit", "specified")
    for model in models:
        for raw in sequence(access.query((model,), "variable", fields)):
            variable = record(raw)
            if variable.get("isvalueconfirmationrequired") is True:
                required.append(_required_binding(model, variable))
    confirmed: list[dict[str, object]] = []
    for path, unit in required:
        value = number(access.call("IVariableManager", "GetVariableValue", path, unit))
        if access.call("IVariableManager", "SetVariableValue", path, value, unit) is not True:
            raise SourceError("owned required-value confirmation failed")
        confirmed.append({"variable": path, "unit": unit, "unchanged_value": value})
    return confirmed


def _required_binding(model: str, variable: dict[str, object]) -> tuple[str, str]:
    """Restrict initialization writes to the exact reviewed G2 required-value allowlist."""
    name, unit = variable.get("name"), variable.get("internalunit")
    path = f"{model}.{name}"
    if path not in _CONFIRMABLE or variable.get("specified") is not True:
        raise SourceError("unreviewed required initialization field; inspect model metadata")
    if not isinstance(unit, str) or not unit:
        raise SourceError("required initialization value has no verified native unit")
    return path, unit
