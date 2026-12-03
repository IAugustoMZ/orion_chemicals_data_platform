"""Evaluate exact first-order responses with explicitly supplied native innovations."""

import math

from tssource.domain.process_source.synthetic.profile import CHANNELS, ReferenceChannel
from tssource.domain.process_source.synthetic.state import SyntheticState


def first_order(previous: float, command: float, tau: float) -> float:
    """Advance one second of constant input; tau zero denotes an immediate channel."""
    return command if tau == 0 else command + (previous - command) * math.exp(-1 / tau)


def target(channel: ReferenceChannel, shared: float, setpoint: float) -> float:
    """Map delayed inputs to the frozen channel target without range clipping."""
    return channel.centre + channel.gain * shared + channel.setpoint_gain * setpoint


def ou(previous: float, innovation: float, tau: float, sd: float) -> float:
    """Advance a zero-mean OU process with stationary SD, independent of chunk size."""
    decay = math.exp(-1 / tau)
    return decay * previous + sd * math.sqrt(1 - decay * decay) * innovation


def advance(state: SyntheticState, driver_draw: float, draws: tuple[float, ...]) -> SyntheticState:
    """Advance all hidden dependencies over the preceding interval before emitting next time."""
    responses = []
    for channel, previous in zip(CHANNELS[:8], state.responses, strict=True):
        delayed = state.index - channel.delay
        shared = state.drivers[-1 - channel.delay] if delayed >= 0 else 0.0
        shared += float(900 <= delayed < 2700)
        setpoint = float(1800 <= delayed < 3600)
        responses.append(first_order(previous, target(channel, shared, setpoint), channel.tau))
    noises = tuple(
        ou(n, draw, 20, channel.noise_sd)
        for n, draw, channel in zip(state.noises, draws, CHANNELS[:8], strict=True)
    )
    driver = ou(state.drivers[-1], driver_draw, 60, 0.1)
    return SyntheticState(
        state.index + 1, tuple(responses), noises, (*state.drivers[-20:], driver)
    )


def clean_values(state: SyntheticState) -> tuple[float | int | bool, ...]:
    """Project clipped synthetic clean values, keeping SP immediate and alarm dependencies."""
    values: list[float | int | bool] = []
    for channel, response, noise in zip(CHANNELS[:8], state.responses, state.noises, strict=True):
        value = response + noise
        if channel.point.source_variable == "flow.sp":
            value = channel.centre + 10 * float(1800 <= state.index < 3600)
        lower, upper = channel.bounds
        values.append(float(min(upper, max(lower, value))))
    return (*values, 1, values[4] > 85)
