"""Validate complete native grids and bounded canonical ordering without file dependencies."""

from collections.abc import Iterator
from datetime import datetime, timedelta

from tssource.domain.process_source.capture import validate_generation
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.model import SourceStatus
from tssource.domain.process_source.observation import CleanSample, ProcessLabel
from tssource.domain.process_source.result import SourceResult
from tssource.domain.process_source.time import map_elapsed


def validate_source(result: SourceResult) -> None:
    """Only complete original-source results may become accepted capture candidates."""
    if result.status is not SourceStatus.COMPLETE or result.actual is None:
        raise SourceError("incomplete source result cannot be published as a completed capture")
    validate_generation(
        result.contract, result.request, result.provenance, result.actual, result.sample_count
    )


def ordered_samples(result: SourceResult) -> Iterator[CleanSample]:
    """Validate one complete instant at a time, then emit its selected points by stable ID."""
    iterator = iter(result.samples)
    known = {point.id: point for point in result.contract.points}
    selected = set(result.request.point_ids)
    count = result.request.window.duration_us // result.request.grid_us
    for index in range(count):
        expected = result.request.window.start + timedelta(
            microseconds=index * result.request.grid_us
        )
        frame: dict[str, CleanSample] = {}
        for _ in selected:
            sample = next(iterator, None)
            if not isinstance(sample, CleanSample) or sample.point.id not in selected:
                raise SourceError("capture sample grid is incomplete or contains an unknown point")
            if sample.point.id in frame or sample.point != known[sample.point.id]:
                raise SourceError(
                    "capture sample has a duplicate key or inconsistent point metadata"
                )
            _clock(sample, expected, result)
            frame[sample.point.id] = sample
        for point_id in sorted(frame):
            yield frame[point_id]
    exhausted = object()
    if next(iterator, exhausted) is not exhausted:
        raise SourceError("capture contains samples beyond its declared complete grid")


def _clock(sample: CleanSample, expected: datetime, result: SourceResult) -> None:
    """Require the declared UTC grid and preserve confirmed raw time within one microsecond."""
    basis = result.contract.time_basis
    if sample.instant.utc != expected or sample.instant.raw_unit is not basis.raw_unit:
        raise SourceError("capture sample time or raw unit conflicts with its declared grid")
    mapped = map_elapsed(sample.instant.raw_value, basis)
    if abs(mapped.utc - sample.instant.utc) > timedelta(microseconds=1):
        raise SourceError("capture raw time does not confirm its UTC grid instant")


def ordered_labels(result: SourceResult) -> tuple[ProcessLabel, ...]:
    """Keep each original logical event once, with its full interval and separate payload."""
    known = {point.id for point in result.contract.points}
    seen: set[str] = set()
    for label in result.labels:
        if label.id in seen or not set(label.point_ids) <= known:
            raise SourceError("capture labels contain duplicate identities or unknown points")
        if (
            not result.request.window.start <= label.interval.start < result.request.window.end
            or label.interval.end > result.request.experiment_end
        ):
            raise SourceError("capture label does not belong to its declared logical onset slice")
        if label.confirmed_at is not None and label.confirmed_at >= result.request.experiment_end:
            raise SourceError("capture label confirmation lies beyond the logical experiment")
        seen.add(label.id)
    return tuple(sorted(result.labels, key=lambda label: (label.interval.start, label.id)))
