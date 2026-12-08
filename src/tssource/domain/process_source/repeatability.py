"""Compare fresh physical trajectories using the independently frozen G4 analog rule."""

from itertools import zip_longest

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.model import BackendKind, SourceStatus
from tssource.domain.process_source.point import PointDataType
from tssource.domain.process_source.result import SourceResult


def compare_physical_runs(first: SourceResult, second: SourceResult) -> float:
    """Require identical metadata/keys/status and return the largest analog difference.

    Raise SourceError for any mismatch, including missing rows. Tolerances cannot be
    supplied by a caller or tuned to an observed result.
    """
    if first.request.backend is not BackendKind.AVEVA or first.status is not SourceStatus.COMPLETE:
        raise SourceError("physical repeatability requires a completed physical source")
    if (
        first.contract != second.contract
        or first.request != second.request
        or first.provenance != second.provenance
        or first.labels != second.labels
        or first.sample_count != second.sample_count
        or first.actual != second.actual
        or first.status != second.status
    ):
        raise SourceError("physical reruns do not have identical reproduction inputs")
    largest = 0.0
    count = 0
    for left, right in zip_longest(first.samples, second.samples):
        if left is None or right is None:
            raise SourceError("physical rerun row counts differ")
        if left.point != right.point or left.instant != right.instant or left.valid != right.valid:
            raise SourceError("physical rerun keys, units, time or status differ")
        a, b = left.value, right.value
        _compare_values(a, b, left.point.data_type)
        largest = max(largest, abs(float(a) - float(b)))
        count += 1
    if count != first.sample_count:
        raise SourceError("physical rerun observed counts differ from declared coverage")
    return largest


def _compare_values(a: float | int | bool, b: float | int | bool, kind: PointDataType) -> None:
    """Keep discrete equality exact while applying the frozen analog engineering rule."""
    if kind is not PointDataType.FLOAT64:
        if type(a) is not type(b) or a != b:
            raise SourceError("physical discrete rerun values differ")
    elif abs(a - b) > max(1e-6, 1e-6 * max(abs(a), abs(b))):
        raise SourceError("physical rerun exceeds the frozen analog tolerance")
