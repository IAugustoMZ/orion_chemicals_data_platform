"""Smoke the clean-source boundary without importing or invoking any simulator."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone

import pytest

from tssource.application.process_source import ProcessSource
from tssource.application.source_selection import SelectProcessSource, resolve_backend
from tssource.domain.plant.builder import PlantBuilder
from tssource.domain.plant.model import ScanClass
from tssource.domain.process_source.capabilities import SourceCapabilities, validate_request
from tssource.domain.process_source.contract import SourceContract, SourceLimits
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import SourceParameter, SyntheticInputs
from tssource.domain.process_source.mapping import bind_to_plant
from tssource.domain.process_source.model import BackendKind, ContinuationKind, SourceOperation
from tssource.domain.process_source.observation import CleanSample, ProcessLabel
from tssource.domain.process_source.point import PointDataType, SourcePoint
from tssource.domain.process_source.provenance import SourceProvenance
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.result import SourceContinuation, SourceResult
from tssource.domain.process_source.time import ElapsedUnit, TimeBasis, TimeWindow, map_elapsed

ORIGIN = datetime(2026, 1, 1, tzinfo=UTC)


def point(policy: ScanClass = ScanClass.ONE_SECOND) -> SourcePoint:
    """Supply a single independently named ideal measurement."""
    return SourcePoint(
        "demo:pv", "PV", "measurement", "unit-1", "kPa", PointDataType.FLOAT64, policy
    )


def contract() -> SourceContract:
    """Describe generated history explicitly instead of implying stored observations."""
    return SourceContract("demo", (point(),), TimeBasis(ORIGIN, ElapsedUnit.SECONDS))


def request() -> SourceRequest:
    """Request a short aligned window of a longer logical experiment."""
    return SourceRequest(
        BackendKind.SYNTHETIC,
        ORIGIN,
        ORIGIN + timedelta(hours=24),
        TimeWindow(ORIGIN, ORIGIN + timedelta(seconds=10)),
        1_000_000,
        ("demo:pv",),
        SyntheticInputs(seed=17),
    )


def capabilities() -> SourceCapabilities:
    """Declare the reference backend's actual supported operation and state kind."""
    return SourceCapabilities(
        BackendKind.SYNTHETIC,
        (SourceOperation.GENERATE,),
        (1_000_000,),
        ContinuationKind.NATIVE,
    )


@pytest.mark.ac("PBI-005-01:AC1")
def test_backend_is_explicit_and_defaults_only_to_synthetic() -> None:
    """Selection never discovers a vendor host or substitutes a different mode."""
    assert resolve_backend(None) is BackendKind.SYNTHETIC
    assert resolve_backend("aveva") is BackendKind.AVEVA
    assert resolve_backend("replay") is BackendKind.REPLAY
    with pytest.raises(SourceError, match="backend"):
        resolve_backend("unknown")


@pytest.mark.ac("PBI-005-01:AC3")
@pytest.mark.ac("PBI-005-01:AC4")
@pytest.mark.parametrize("policy", [ScanClass.ONE_SECOND, ScanClass.EXCEPTION, ScanClass.LAB])
def test_contract_declares_source_and_preserves_sampling(policy: ScanClass) -> None:
    """A grid sample does not invent a lab or exception arrival denominator."""
    source = replace(contract(), points=(point(policy),))
    validate_request(request(), source, capabilities())
    assert source.owner == "orion-simulation-lab"
    assert source.interface_version == 1 and source.interface
    assert source.source_id == "demo" and "value" in source.fields
    assert source.time_basis.origin == ORIGIN
    assert source.limits.max_concurrency == 1
    assert source.available_history is None and source.history_kind.value == "generated"
    assert source.points[0].scan_class is policy
    assert source.points[0].expected_interval_seconds == policy.interval_seconds


@pytest.mark.ac("PBI-005-01:AC2")
@pytest.mark.parametrize(
    "change",
    [
        {"point_ids": ("demo:missing",)},
        {"operation": SourceOperation.CAPTURE},
        {"grid_us": 5_000_000},
    ],
)
def test_rejection_precedes_backend_factory(change: dict[str, object]) -> None:
    """Invalid identity/capability requests have no adapter construction side effects."""
    calls: list[str] = []

    def forbidden_factory() -> ProcessSource:
        """Fail visibly if validation ever constructs the adapter too early."""
        calls.append("called")
        raise AssertionError("adapter must not be constructed")

    selection = SelectProcessSource({BackendKind.SYNTHETIC: forbidden_factory})
    with pytest.raises(SourceError):
        selection.execute(replace(request(), **change), contract(), capabilities())
    assert calls == []


@pytest.mark.ac("PBI-005-01:AC2")
@pytest.mark.parametrize("bad", [0, -1, True])
def test_grid_is_a_positive_integer(bad: int) -> None:
    """Reject booleans as numeric grid values as well as empty/reversed grids."""
    with pytest.raises(SourceError, match="grid"):
        replace(request(), grid_us=bad)


@pytest.mark.ac("PBI-005-01:AC2")
def test_time_seed_bounds_and_finite_values() -> None:
    """Representative malformed inputs fail at native construction or request validation."""
    for bad in (ORIGIN.replace(tzinfo=None), ORIGIN.astimezone(timezone(timedelta(hours=1)))):
        with pytest.raises(SourceError, match="UTC"):
            replace(request(), origin=bad)
    with pytest.raises(SourceError):
        TimeWindow(ORIGIN, ORIGIN)
    with pytest.raises(SourceError, match="seed"):
        SyntheticInputs(seed=-1)
    with pytest.raises(SourceError, match="range"):
        replace(point(), range_min=float("nan"), range_max=100.0)
    with pytest.raises(SourceError, match="unique"):
        replace(request(), point_ids=("demo:pv", "demo:pv"))
    with pytest.raises(SourceError, match="aligned"):
        replace(
            request(),
            window=TimeWindow(ORIGIN + timedelta(microseconds=1), ORIGIN + timedelta(seconds=3)),
        )
    with pytest.raises(SourceError, match="sample"):
        validate_request(
            request(), replace(contract(), limits=SourceLimits(max_samples=1)), capabilities()
        )
    with pytest.raises(SourceError, match="finite"):
        SourceParameter("gain", (1, float("nan")))
    with pytest.raises(SourceError, match="time reference"):
        validate_request(
            request(),
            replace(
                contract(),
                time_basis=TimeBasis(ORIGIN + timedelta(seconds=1), ElapsedUnit.SECONDS),
            ),
            capabilities(),
        )


@pytest.mark.ac("PBI-005-01:AC5")
def test_provenance_does_not_relabel_a_backend() -> None:
    """Replay records original generation identity and never hides a fallback."""
    source = SourceProvenance(
        BackendKind.SYNTHETIC,
        BackendKind.SYNTHETIC,
        BackendKind.SYNTHETIC,
        "tssource-v1",
        "python-test",
        profile_id="reference-v1",
        seed=17,
    )
    assert source.seed == 17 and source.profile_id == "reference-v1"
    with pytest.raises(SourceError, match="backend"):
        replace(source, effective_backend=BackendKind.AVEVA)
    replay = replace(
        source,
        requested_backend=BackendKind.REPLAY,
        effective_backend=BackendKind.REPLAY,
        capture_id="a" * 64,
    )
    assert replay.origin_backend is BackendKind.SYNTHETIC
    with pytest.raises(SourceError, match="capture"):
        replace(replay, capture_id=None)


@pytest.mark.ac("PBI-005-01:AC6")
@pytest.mark.parametrize(
    ("unit", "value"),
    [
        (ElapsedUnit.SECONDS, 2),
        (ElapsedUnit.MILLISECONDS, 2000),
        (ElapsedUnit.MICROSECONDS, 2_000_000),
        (ElapsedUnit.MINUTES, 1),
    ],
)
def test_raw_elapsed_time_is_retained(unit: ElapsedUnit, value: int) -> None:
    """UTC derives from the declared origin/unit rather than polling wall time."""
    instant = map_elapsed(value, TimeBasis(ORIGIN, unit))
    expected = 60 if unit is ElapsedUnit.MINUTES else 2
    assert instant.utc == ORIGIN + timedelta(seconds=expected)
    assert instant.raw_value == value and instant.raw_unit is unit
    with pytest.raises(SourceError, match="finite"):
        map_elapsed(float("inf"), TimeBasis(ORIGIN, unit))


@pytest.mark.ac("PBI-005-01:AC7")
@pytest.mark.ac("PBI-005-01:AC3")
def test_plant_binding_is_explicit_and_exact() -> None:
    """Reject unknown identities and incompatible units/types; retain actual policy."""
    plant = PlantBuilder().build(17)
    instrument = plant.instruments[0]
    candidate = SourcePoint(
        "demo:mapped",
        "PV",
        "measurement",
        instrument.equipment_id,
        instrument.canonical_unit,
        PointDataType(instrument.data_type),
        ScanClass.EXCEPTION,
    )
    bound = bind_to_plant(candidate, instrument.id, plant)
    assert bound.plant_point_id == instrument.id
    assert bound.scan_class is instrument.scan_class
    for modified, identity in (
        (candidate, "missing"),
        (replace(candidate, unit="wrong"), instrument.id),
        (replace(candidate, data_type=PointDataType.BOOL), instrument.id),
    ):
        with pytest.raises(SourceError):
            bind_to_plant(modified, identity, plant)


@pytest.mark.ac("PBI-005-01:AC2")
@pytest.mark.ac("PBI-005-01:AC5")
def test_native_result_keeps_private_labels_separate() -> None:
    """A native value stream carries coverage/state without leaking process explanations."""
    instant = map_elapsed(0, contract().time_basis)
    sample = CleanSample(point(), instant, 123.0)
    label = ProcessLabel("input-1", (point().id,), "feed_change", request().window)
    provenance = SourceProvenance(
        BackendKind.SYNTHETIC,
        BackendKind.SYNTHETIC,
        BackendKind.SYNTHETIC,
        "v1",
        "python-test",
        profile_id="reference-v1",
        seed=17,
    )
    state = SourceContinuation(
        BackendKind.SYNTHETIC, ContinuationKind.NATIVE, "a" * 64, 10_000_000
    )
    result = SourceResult(
        contract(),
        request(),
        provenance,
        request().window,
        (sample,) * 10,
        10,
        labels=(label,),
        continuation=state,
    )
    assert tuple(result.samples) == (sample,) * 10
    assert result.labels == (label,) and not hasattr(sample, "parameters")
    assert result.continuation == state
    with pytest.raises(SourceError, match="complete"):
        replace(result, sample_count=9)
    with pytest.raises(SourceError, match="kind"):
        replace(state, kind=ContinuationKind.SESSION)
    for bad_value in (True, float("inf")):
        with pytest.raises(SourceError, match="finite"):
            replace(sample, value=bad_value)


@pytest.mark.ac("PBI-005-01:AC1")
@pytest.mark.ac("PBI-005-01:AC2")
def test_selected_adapter_failure_propagates_without_fallback() -> None:
    """A valid request reaches one adapter; its failure never invokes another factory."""
    calls: list[str] = []
    failure = SourceError("selected source failed", category="unavailable")

    class FailedSource:
        """Supply a failing source to exercise orchestration without external dependencies."""

        def execute(
            self,
            request: SourceRequest,
            continuation: SourceContinuation | None = None,
        ) -> SourceResult:
            """Record the one attempted operation and preserve its error identity."""
            calls.append(request.backend.value)
            raise failure

    def other_factory() -> ProcessSource:
        """Detect accidental probing or failover to an unrequested backend."""
        raise AssertionError("another backend must not be constructed")

    selection = SelectProcessSource(
        {BackendKind.SYNTHETIC: FailedSource, BackendKind.AVEVA: other_factory}
    )
    with pytest.raises(SourceError) as caught:
        selection.execute(request(), contract(), capabilities())
    assert caught.value is failure and calls == ["synthetic"]
    with pytest.raises(SourceError, match="unavailable"):
        SelectProcessSource({}).execute(request(), contract(), capabilities())
