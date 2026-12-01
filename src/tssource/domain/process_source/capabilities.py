"""Validate declared source capabilities before an adapter is constructed or invoked."""

from dataclasses import dataclass

from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import SyntheticInputs
from tssource.domain.process_source.model import BackendKind, ContinuationKind, SourceOperation
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.validation import integer


@dataclass(frozen=True, slots=True)
class SourceCapabilities:
    """Declare actual operations/grid/state support without a universal solver promise."""

    backend: BackendKind
    operations: tuple[SourceOperation, ...]
    grid_us: tuple[int, ...]
    continuation: ContinuationKind

    def __post_init__(self) -> None:
        """Reject unknown capabilities, mutable declarations and duplicate grids."""
        if not isinstance(self.backend, BackendKind) or not isinstance(
            self.continuation, ContinuationKind
        ):
            raise SourceError("unsupported backend or continuation capability")
        if (
            not isinstance(self.operations, tuple)
            or not self.operations
            or any(not isinstance(op, SourceOperation) for op in self.operations)
            or len(set(self.operations)) != len(self.operations)
        ):
            raise SourceError("operations must be unique declared capabilities")
        if (
            not isinstance(self.grid_us, tuple)
            or not self.grid_us
            or len(set(self.grid_us)) != len(self.grid_us)
        ):
            raise SourceError("grids must be a unique nonempty tuple")
        for grid in self.grid_us:
            integer(grid, "supported grid", 1)
        expected = {
            BackendKind.SYNTHETIC: ContinuationKind.NATIVE,
            BackendKind.AVEVA: ContinuationKind.SESSION,
            BackendKind.REPLAY: ContinuationKind.CURSOR,
        }[self.backend]
        if self.continuation not in (ContinuationKind.NONE, expected):
            raise SourceError("continuation capability does not belong to this backend")


def validate_request(
    request: SourceRequest, contract: SourceContract, capabilities: SourceCapabilities
) -> None:
    """Reconcile typed inputs with identity, work limits and declared supported behaviour."""
    if request.origin != contract.time_basis.origin:
        raise SourceError("request origin does not match the source time reference")
    if (
        request.backend is not capabilities.backend
        or request.operation not in capabilities.operations
    ):
        raise SourceError("backend does not support the requested operation")
    if request.grid_us not in capabilities.grid_us:
        raise SourceError("backend does not support the requested grid")
    if (
        isinstance(request.inputs, SyntheticInputs)
        and request.inputs.profile_id == "reference-v1"
        and request.grid_us != 1_000_000
    ):
        raise SourceError("reference-v1 supports only its declared one-second grid")
    known = {point.id for point in contract.points}
    if not set(request.point_ids) <= known:
        raise SourceError("requested point identity is unknown to the declared source")
    _validate_limits(request, contract)


def _validate_limits(request: SourceRequest, contract: SourceContract) -> None:
    """Bound the whole logical experiment so small execution slices cannot evade caps."""
    limits = contract.limits
    if len(request.point_ids) > limits.max_points:
        raise SourceError("requested point count exceeds the source limit")
    if request.experiment_duration_us > limits.max_duration_us:
        raise SourceError("logical duration exceeds the source limit")
    count = (request.experiment_duration_us // request.grid_us) * len(request.point_ids)
    if count > limits.max_samples:
        raise SourceError("evaluated sample count exceeds the source limit")
