"""Keep numerical continuation native, immutable and independently shape-validated."""

from dataclasses import dataclass
from typing import cast

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import SourceParameter
from tssource.domain.process_source.synthetic.profile import CHANNELS
from tssource.domain.process_source.validation import finite, integer


@dataclass(frozen=True, slots=True)
class SyntheticState:
    """Retain the last emitted grid index, eight responses/noises and delayed OU history."""

    index: int
    responses: tuple[float, ...]
    noises: tuple[float, ...]
    drivers: tuple[float, ...]

    def __post_init__(self) -> None:
        """Reject mutable, wrongly sized or nonfinite state before numerical advancement."""
        integer(self.index, "synthetic state index")
        for values, size in (
            (self.responses, 8),
            (self.noises, 8),
            (self.drivers, min(self.index + 1, 21)),
        ):
            if not isinstance(values, tuple) or len(values) != size:
                raise SourceError("invalid synthetic state shape")
            for value in values:
                finite(value, "synthetic state value")

    def parameters(self) -> tuple[SourceParameter, ...]:
        """Encode numerical state as the existing immutable native parameter payload."""
        return (
            SourceParameter("index", self.index),
            SourceParameter("responses", self.responses),
            SourceParameter("noises", self.noises),
            SourceParameter("drivers", self.drivers),
        )


def initial_state() -> SyntheticState:
    """Initialize the zero-time sample at declared centres without pre-experiment noise."""
    return SyntheticState(0, tuple(c.centre for c in CHANNELS[:8]), (0.0,) * 8, (0.0,))


def restore_state(values: tuple[SourceParameter, ...]) -> SyntheticState:
    """Decode only the exact schema; reject foreign scalar/container types without coercion."""
    if tuple(p.name for p in values) != ("index", "responses", "noises", "drivers"):
        raise SourceError("invalid synthetic state fields")
    index = values[0].value
    if type(index) is not int:
        raise SourceError("invalid synthetic state index")
    arrays: list[tuple[float, ...]] = []
    for parameter in values[1:]:
        raw = parameter.value
        if not isinstance(raw, tuple) or any(type(v) not in (int, float) for v in raw):
            raise SourceError("invalid synthetic state numeric payload")
        arrays.append(tuple(float(cast(float | int, v)) for v in raw))
    return SyntheticState(index, arrays[0], arrays[1], arrays[2])
