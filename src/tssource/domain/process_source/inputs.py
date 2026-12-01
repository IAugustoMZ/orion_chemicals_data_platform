"""Backend-specific native inputs prevent meaningless seed/model combinations."""

from dataclasses import dataclass
from typing import TypeAlias

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.validation import digest, finite, integer, text, unique

NativeValue: TypeAlias = str | int | float | bool | None | tuple["NativeValue", ...]


def _native(value: NativeValue) -> None:
    """Reject mutable or foreign values and nonfinite nested numeric parameters."""
    if isinstance(value, tuple):
        for item in value:
            _native(item)
    elif isinstance(value, (float, int)) and not isinstance(value, bool):
        finite(value, "parameter value")
    elif value is not None and type(value) not in (str, bool):
        raise SourceError("parameter must contain immutable native values")


@dataclass(frozen=True, slots=True)
class SourceParameter:
    """Name an immutable reproducibility input without executable expressions."""

    name: str
    value: NativeValue

    def __post_init__(self) -> None:
        """Require a usable name and native, finite payload."""
        text(self.name, "parameter name")
        _native(self.value)


def validate_parameters(parameters: tuple[SourceParameter, ...]) -> None:
    """Require immutable uniquely named parameters so input order cannot hide duplicates."""
    if not isinstance(parameters, tuple) or any(
        not isinstance(p, SourceParameter) for p in parameters
    ):
        raise SourceError("parameters must be an immutable tuple of SourceParameter")
    unique(tuple(p.name for p in parameters), "parameter names", allow_empty=True)


@dataclass(frozen=True, slots=True)
class SyntheticInputs:
    """Only synthetic generation claims seeded profile-based reproducibility."""

    seed: int = 42
    profile_id: str = "reference-v1"
    parameters: tuple[SourceParameter, ...] = ()

    def __post_init__(self) -> None:
        """Reject invalid seeds, missing profile identity and ambiguous parameters."""
        integer(self.seed, "synthetic seed")
        text(self.profile_id, "profile id")
        validate_parameters(self.parameters)


@dataclass(frozen=True, slots=True)
class AvevaInputs:
    """Identify a reviewed model/baseline; no seed pretends to control the solver."""

    model_id: str
    baseline_id: str
    parameters: tuple[SourceParameter, ...] = ()

    def __post_init__(self) -> None:
        """Require explicit physical identities and data-only parameters."""
        text(self.model_id, "model id")
        text(self.baseline_id, "baseline id")
        validate_parameters(self.parameters)


@dataclass(frozen=True, slots=True)
class ReplayInputs:
    """Bind replay to content identity instead of an inferred file or generator."""

    capture_id: str

    def __post_init__(self) -> None:
        """Require a canonical content digest before source lookup."""
        digest(self.capture_id, "capture id")


SourceInputs: TypeAlias = SyntheticInputs | AvevaInputs | ReplayInputs
