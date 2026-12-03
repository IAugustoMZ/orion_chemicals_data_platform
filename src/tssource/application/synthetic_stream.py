"""Reconstruct bounded native trajectories and project canonical clean-value streams."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import timedelta

from tssource.application.signal_draws import SignalDraws
from tssource.domain.process_source.observation import CleanSample
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.synthetic.dynamics import advance, clean_values
from tssource.domain.process_source.synthetic.profile import CHANNELS
from tssource.domain.process_source.synthetic.state import SyntheticState, initial_state
from tssource.domain.process_source.time import ElapsedUnit, SourceInstant


@dataclass(frozen=True, slots=True)
class SyntheticTrajectory:
    """Reiterate a slice from its immutable incoming state without retaining sample buffers."""

    draws: SignalDraws
    seed: int
    incoming: SyntheticState | None
    end_index: int

    def states(self) -> Iterator[SyntheticState]:
        """Yield centres at zero, then advance over preceding intervals in exact order."""
        state = self.incoming
        if state is None:
            state = initial_state()
            yield state
        while state.index + 1 < self.end_index:
            index = state.index + 1
            innovations = tuple(
                self.draws.normal(self.seed, c.point.id, "independent-ou", index)
                if c.noise_sd
                else 0.0
                for c in CHANNELS[:8]
            )
            state = advance(
                state, self.draws.normal(self.seed, "$driver", "shared-ou", index), innovations
            )
            yield state


@dataclass(frozen=True, slots=True)
class SyntheticSamples(Iterable[CleanSample]):
    """Project only requested channels in canonical profile order, one instant at a time."""

    trajectory: SyntheticTrajectory
    request: SourceRequest

    def __iter__(self) -> Iterator[CleanSample]:
        """Return a fresh stream with native elapsed/UTC time and original policy metadata."""
        selected = tuple(
            (i, c.point) for i, c in enumerate(CHANNELS) if c.point.id in self.request.point_ids
        )
        for state in self.trajectory.states():
            values = clean_values(state)
            instant = SourceInstant(
                self.request.origin + timedelta(seconds=state.index),
                state.index,
                ElapsedUnit.SECONDS,
            )
            for index, point in selected:
                yield CleanSample(point, instant, values[index])
