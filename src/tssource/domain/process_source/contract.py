"""A source contract makes identity, policy, time, limits and history explicit."""

from dataclasses import dataclass, field
from enum import StrEnum

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.point import SourcePoint
from tssource.domain.process_source.time import TimeBasis, TimeWindow
from tssource.domain.process_source.validation import integer, text, unique


class HistoryKind(StrEnum):
    """Separate generated-on-request history from already recorded observations."""

    GENERATED = "generated"
    RECORDED = "recorded"


@dataclass(frozen=True, slots=True)
class SourceLimits:
    """A source may tighten, but cannot exceed, the approved initial work bounds."""

    max_points: int = 32
    max_duration_us: int = 604_800_000_000
    max_samples: int = 2_000_000
    max_concurrency: int = 1
    max_batch_instants: int = 3600

    def __post_init__(self) -> None:
        """Validate native integer caps before any resource is requested."""
        integer(self.max_points, "point limit", 1, 32)
        integer(self.max_duration_us, "duration limit", 1, 604_800_000_000)
        integer(self.max_samples, "sample limit", 1, 2_000_000)
        integer(self.max_concurrency, "concurrency limit", 1, 1)
        integer(self.max_batch_instants, "batch limit", 1, 3600)


@dataclass(frozen=True, slots=True)
class SourceContract:
    """Declare source observations without confusing evaluation grids and arrivals."""

    source_id: str
    points: tuple[SourcePoint, ...]
    time_basis: TimeBasis
    owner: str = "orion-simulation-lab"
    interface: str = "tssource.process-source"
    interface_version: int = 1
    limits: SourceLimits = field(default_factory=SourceLimits)
    history_kind: HistoryKind = HistoryKind.GENERATED
    available_history: TimeWindow | None = None

    def __post_init__(self) -> None:
        """Reject incomplete declarations, ambiguous point identities and false history."""
        for label, value in (
            ("source id", self.source_id),
            ("owner", self.owner),
            ("interface", self.interface),
        ):
            text(value, label)
        integer(self.interface_version, "interface version", 1, 1)
        if not isinstance(self.time_basis, TimeBasis) or not isinstance(self.limits, SourceLimits):
            raise SourceError("source requires typed time basis and limits")
        if not isinstance(self.points, tuple) or any(
            not isinstance(p, SourcePoint) for p in self.points
        ):
            raise SourceError("source points must be an immutable typed tuple")
        unique(tuple(p.id for p in self.points), "source point ids")
        if any(not p.id.startswith(self.source_id + ":") for p in self.points):
            raise SourceError("point identity must belong to the declared source namespace")
        self._validate_history()

    def _validate_history(self) -> None:
        """Keep existing-history claims distinct from generated-on-request observations."""
        if not isinstance(self.history_kind, HistoryKind):
            raise SourceError("unsupported history kind")
        if self.history_kind is HistoryKind.RECORDED:
            if not isinstance(self.available_history, TimeWindow):
                raise SourceError("recorded source must declare available history")
        elif self.available_history is not None:
            raise SourceError("generated source cannot claim existing available history")

    @property
    def fields(self) -> tuple[str, ...]:
        """Expose schema-1 sample fields for contract/example reconciliation."""
        return (
            "point_id",
            "utc",
            "raw_elapsed",
            "raw_unit",
            "value",
            "unit",
            "data_type",
            "scan_class",
            "expected_interval_seconds",
            "validity",
        )
