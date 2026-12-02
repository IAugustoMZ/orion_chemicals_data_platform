"""Map only reviewed controller channels using discovered native units and types."""

from typing import Protocol

from tssource.domain.plant.model import ScanClass
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.point import PointDataType, SourcePoint
from tssource.infrastructure.aveva.native_values import record, sequence

_CHANNELS = (
    ("FC1", "Mass_Flow", ("PV", "SP", "OP")),
    ("TC2", "Temperature", ("PV", "SP", "OP")),
    ("PC1", "Pressure", ("PV", "OP")),
    ("LC1", "Fraction", ("PV",)),
    ("LC2", "Fraction", ("PV",)),
)
_ROLES = {"PV": "ideal_measurement", "SP": "controller_setpoint", "OP": "controller_output"}


class ModelQueries(Protocol):
    """Isolate native metadata mapping from live SDK task execution."""

    def query(self, path: tuple[str, ...], kind: str, fields: tuple[str, ...]) -> object:
        """Return native structural metadata for one reviewed model resource."""
        ...


def discover_points(access: ModelQueries) -> tuple[SourcePoint, ...]:
    """Return ten justified ideal/controller channels, preserving actual native units."""
    points: list[SourcePoint] = []
    for controller, kind, requested in _CHANNELS:
        rows = sequence(access.query((controller,), "variable", ("name", "vartype", "uom")))
        for name in requested:
            matches = [record(row) for row in rows if record(row).get("name") == name]
            expected = "Signal" if name == "OP" else kind
            if len(matches) != 1 or matches[0].get("vartype") != expected:
                raise SourceError(
                    "reviewed controller channel is absent or has an incompatible type"
                )
            unit = matches[0].get("uom")
            if not isinstance(unit, str) or not unit.strip():
                raise SourceError("reviewed controller channel has no native unit")
            variable = f"{controller}.{name}"
            points.append(
                SourcePoint(
                    f"aveva:g2-deethanizer:{variable}",
                    variable,
                    _ROLES[name],
                    controller,
                    unit,
                    PointDataType.FLOAT64,
                    ScanClass.ONE_SECOND,
                )
            )
    return tuple(points)
