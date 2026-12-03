"""Prove the frozen reference process independently of vendor assets and capture files."""

import hashlib
import math
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from tssource.bootstrap import build_synthetic_source
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import NativeValue, SourceParameter, SyntheticInputs
from tssource.domain.process_source.model import BackendKind
from tssource.domain.process_source.observation import ProcessLabel
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.result import SourceContinuation
from tssource.domain.process_source.synthetic.dynamics import first_order, target
from tssource.domain.process_source.synthetic.profile import ReferenceProcessProfile
from tssource.domain.process_source.time import TimeWindow

ORIGIN = datetime(2026, 1, 1, tzinfo=UTC)
PROFILE = ReferenceProcessProfile()
IDS = tuple(channel.point.id for channel in PROFILE.channels)


def request(
    seed: int = 17,
    start: int = 0,
    end: int = 86400,
    duration: int = 86400,
    points: tuple[str, ...] = IDS,
) -> SourceRequest:
    """Declare a slice while preserving a stable UTC logical experiment and native inputs."""
    return SourceRequest(
        BackendKind.SYNTHETIC,
        ORIGIN,
        ORIGIN + timedelta(seconds=duration),
        TimeWindow(ORIGIN + timedelta(seconds=start), ORIGIN + timedelta(seconds=end)),
        1_000_000,
        points,
        SyntheticInputs(seed),
    )


def fingerprint(
    seed: int,
    hours: int,
) -> tuple[str, tuple[ProcessLabel, ...], SourceContinuation | None, int]:
    """Consume bounded streams, preserving logical order without retaining a day in RAM."""
    source = build_synthetic_source()
    digest = hashlib.sha256()
    state = None
    labels = []
    count = 0
    for start in range(0, 86400, hours * 3600):
        result = source.execute(request(seed, start, start + hours * 3600), state)
        assert result.continuation is not None
        # Reconstruct the immutable native envelope as a caller restoring stored state would.
        state = replace(result.continuation, values=tuple(result.continuation.values))
        labels.extend(result.labels)
        for sample in result.samples:
            assert sample.valid and math.isfinite(sample.value)
            assert sample.instant.utc == ORIGIN + timedelta(seconds=sample.instant.raw_value)
            if sample.point.range_min is not None:
                assert sample.point.range_min <= sample.value <= sample.point.range_max
            assert (
                sample.point.expected_interval_seconds == sample.point.scan_class.interval_seconds
            )
            digest.update(repr((sample.point.id, sample.instant.raw_value, sample.value)).encode())
            count += 1
    return digest.hexdigest(), tuple(labels), state, count


@pytest.mark.ac("PBI-005-03:AC1")
@pytest.mark.ac("PBI-005-03:AC4")
@pytest.mark.ac("PBI-005-03:AC6")
@pytest.mark.parametrize("seed", [17, 29, 43])
def test_full_day_is_exact_across_hour_and_six_hour_restoration(seed: int) -> None:
    """Prove a full-day fixture's values, labels and restored state across execution slices."""
    hourly = fingerprint(seed, 1)
    assert hourly == fingerprint(seed, 6)
    assert hourly[3] == 864000
    other_seed = {17: 29, 29: 43, 43: 17}[seed]
    other = build_synthetic_source().execute(request(other_seed, end=60))
    same = build_synthetic_source().execute(request(seed, end=60))
    assert list(other.samples) != list(same.samples)
    assert len(PROFILE.channels) == 10
    assert len({channel.point.role for channel in PROFILE.channels}) == 10


@pytest.mark.ac("PBI-005-03:AC2")
@pytest.mark.ac("PBI-005-03:AC3")
def test_noiseless_gains_delays_and_five_time_constants() -> None:
    """Check isolated first-order analytic gains and settling without stochastic variation."""
    for channel in PROFILE.channels[:8]:
        if channel.tau == 0:
            continue
        value = channel.centre
        for index in range(channel.delay + 5 * int(channel.tau) + 1):
            # A step at zero drives the preceding interval only after its declared delay.
            command = target(channel, 1.0 if index > channel.delay else 0.0, 0.0)
            value = first_order(value, command, channel.tau)
            elapsed = max(0, index - channel.delay)
            expected = channel.centre + channel.gain * (1 - math.exp(-elapsed / channel.tau))
            assert value == pytest.approx(expected, abs=1e-9 * channel.span)
        assert abs(value - (channel.centre + channel.gain)) <= 0.05 * abs(channel.gain)
        assert target(channel, 0.0, 1.0) == channel.centre + channel.setpoint_gain


@pytest.mark.ac("PBI-005-03:AC2")
@pytest.mark.ac("PBI-005-03:AC3")
def test_executed_noiseless_trajectory_matches_analytic_overlapping_steps() -> None:
    """Compare actual emitted values with independently calculated delayed rectangular inputs."""
    from tssource.application.synthetic_source import GenerateSynthetic

    class ZeroDraws:
        """Remove variation through the draw port without modifying the approved profile."""

        def normal(self, seed: int, identity: str, purpose: str, index: int) -> float:
            """Return the zero innovation for any valid logical key."""
            return 0.0

    # Independent constants from the approved table, not the implementation's recurrence.
    constants = {
        "flow.pv": (80, 10, 10, 10, 0),
        "flow.out": (40, 2, 5, 5, 0),
        "pump.pressure": (600, 30, 25, 15, 2),
        "vessel.level": (55, 3, 2, 90, 5),
        "vessel.temperature": (80, -2, -1, 120, 20),
        "vessel.pressure": (250, 10, 3, 30, 5),
        "analyzer.concentration": (50, 1, 0.5, 60, 10),
    }

    def response(time: float, onset: int, tau: float, delay: int) -> float:
        """Compute analytic unit-step response independently of the discrete implementation."""
        return 1 - math.exp(-max(0, time - onset - delay) / tau)

    result = GenerateSynthetic(ZeroDraws()).execute(request(end=4300, duration=4300))
    for sample in result.samples:
        name, time = sample.point.source_variable, sample.instant.raw_value
        if name in constants:
            centre, gain, sp_gain, tau, delay = constants[name]
            shared = response(time, 900, tau, delay) - response(time, 2700, tau, delay)
            step = response(time, 1800, tau, delay) - response(time, 3600, tau, delay)
            expected = centre + gain * shared + sp_gain * step
            assert sample.value == pytest.approx(expected, abs=1e-9)
        elif name == "flow.sp":
            assert sample.value == (90.0 if 1800 <= time < 3600 else 80.0)
        elif name == "pump.mode":
            assert sample.value == 1 and type(sample.value) is int
        else:
            assert sample.value is False


@pytest.mark.ac("PBI-005-03:AC5")
def test_selection_and_order_do_not_change_hidden_dependencies() -> None:
    """Require identical projections even when the alarm's level output is omitted."""
    source = build_synthetic_source()
    base = request(end=3700)
    all_samples = list(source.execute(base).samples)
    selected = (IDS[-1], IDS[0], IDS[5])
    subset = list(source.execute(replace(base, point_ids=selected)).samples)
    assert subset == [s for s in all_samples if s.point.id in selected]
    assert subset == list(source.execute(replace(base, point_ids=selected[::-1])).samples)
    assert type(next(s.value for s in all_samples if s.point.id == IDS[-2])) is int
    assert type(next(s.value for s in subset if s.point.id == IDS[-1])) is bool


@pytest.mark.ac("PBI-005-03:AC7")
@pytest.mark.ac("PBI-005-03:AC6")
def test_labels_belong_to_logical_events_and_never_enter_samples() -> None:
    """Preserve one private logical explanation across seeds and adjacent execution slices."""
    source = build_synthetic_source()
    whole = source.execute(request(end=4000, duration=4000))
    labels = whole.labels
    assert labels == source.execute(request(43, end=4000, duration=4000)).labels
    first = source.execute(request(end=2000, duration=4000))
    second = source.execute(request(start=2000, end=4000, duration=4000), first.continuation)
    assert first.labels + second.labels == labels
    assert [(label.interval.start - ORIGIN).total_seconds() for label in labels] == [900, 1800]
    assert [(label.interval.end - ORIGIN).total_seconds() for label in labels] == [2700, 3600]
    assert all(label.point_ids and label.kind and label.parameters for label in labels)
    assert all(not hasattr(sample, "parameters") for sample in whole.samples)
    short = source.execute(request(end=2000, duration=2000))
    assert all(label.interval.end <= ORIGIN + timedelta(seconds=2000) for label in short.labels)


@pytest.mark.ac("PBI-005-03:AC8")
def test_portable_provenance_and_repeatable_iterable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Generate synthetic values while rejecting every attempted vendor-module import."""
    import builtins

    original = builtins.__import__

    def guarded(name: str, *args: object, **kwargs: object) -> object:
        """Fail if portable generation crosses the explicitly forbidden vendor boundary."""
        assert name.split(".")[0] not in {"clr", "pythonnet", "simcentralconnect"}
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    result = build_synthetic_source().execute(request(end=30))
    assert list(result.samples) == list(result.samples)
    assert result.provenance.seed == 17
    assert result.provenance.profile_id == "reference-v1"
    assert result.provenance.origin_backend is BackendKind.SYNTHETIC
    assert result.contract.available_history is None
    assert result.contract.history_kind.value == "generated"


@pytest.mark.parametrize(
    "change",
    [
        {"inputs": SyntheticInputs(profile_id="unknown")},
        {"inputs": SyntheticInputs(parameters=(SourceParameter("unknown", 1),))},
        {"grid_us": 2_000_000},
        {"point_ids": ("synthetic:reference-v1:unknown",)},
        {"experiment_end": ORIGIN + timedelta(days=8)},
    ],
)
def test_invalid_requests_fail_before_draws(change: dict[str, object]) -> None:
    """Reject unsupported work before asking an innovation adapter to do anything."""
    from tssource.application.synthetic_source import GenerateSynthetic

    class ForbiddenDraws:
        """Expose any premature innovation request as a failed validation-order contract."""

        def normal(self, seed: int, identity: str, purpose: str, index: int) -> float:
            """Refuse all draws because this request must fail before numerical execution."""
            raise AssertionError("invalid requests must not draw")

    with pytest.raises(SourceError):
        GenerateSynthetic(ForbiddenDraws()).execute(replace(request(end=60), **change))


def test_invalid_native_state_and_position_are_rejected() -> None:
    """Do not resume missing, foreign or misplaced continuation envelopes."""
    source = build_synthetic_source()
    state = source.execute(request(end=30)).continuation
    for broken in [
        replace(state, values=()),
        replace(state, configuration_hash="0" * 64),
        replace(state, position_us=29_000_000),
    ]:
        with pytest.raises(SourceError):
            source.execute(request(start=30, end=60), broken)
    with pytest.raises(SourceError):
        source.execute(request(start=30, end=60))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("index", True),
        ("index", 28),
        ("responses", (0.0,)),
        ("noises", (True,) * 8),
        ("drivers", (0.0,) * 22),
    ],
)
def test_native_state_schema_rejection_precedes_innovations(
    field: str, value: NativeValue
) -> None:
    """Reject malformed native state fields before recurrence can consume innovations."""
    from tssource.application.synthetic_source import GenerateSynthetic

    class ForbiddenDraws:
        """Detect draws triggered before incompatible state was rejected."""

        def normal(self, seed: int, identity: str, purpose: str, index: int) -> float:
            """Refuse numerical work for the malformed continuation."""
            raise AssertionError("bad state must fail before draws")

    state = build_synthetic_source().execute(request(end=30)).continuation
    values = tuple(
        SourceParameter(p.name, value if p.name == field else p.value) for p in state.values
    )
    with pytest.raises(SourceError):
        GenerateSynthetic(ForbiddenDraws()).execute(
            request(start=30, end=60), replace(state, values=values)
        )


def test_hidden_work_is_bounded_and_state_binding_excludes_selection() -> None:
    """Charge hidden dependencies to work limits and bind numerical state to seed/config."""
    source = build_synthetic_source()
    with pytest.raises(SourceError, match="dependencies"):
        source.execute(request(end=60, duration=200001, points=(IDS[-1],)))
    state = source.execute(request(end=30)).continuation
    assert len(next(p.value for p in state.values if p.name == "drivers")) == 21
    changed = request(start=30, end=60, points=(IDS[-1],))
    assert source.execute(changed, state).sample_count == 30
    for inputs in (SyntheticInputs(seed=29), SyntheticInputs(seed=43)):
        with pytest.raises(SourceError, match="configuration"):
            source.execute(replace(changed, inputs=inputs), state)


def test_synthetic_clipping_and_alarm_use_clean_hidden_level() -> None:
    """Clip synthetic excursions only and derive the native alarm from clean observed level."""
    from tssource.domain.process_source.synthetic.dynamics import clean_values
    from tssource.domain.process_source.synthetic.state import SyntheticState

    state = SyntheticState(
        0, (300.0, 80.0, -30.0, 1600.0, 90.0, 80.0, 250.0, 50.0), (0.0,) * 8, (0.0,)
    )
    values = clean_values(state)
    assert values[0] == 200.0 and values[2] == 0.0 and values[3] == 1500.0
    assert values[-1] is True and type(values[-2]) is int
