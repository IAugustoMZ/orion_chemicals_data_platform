"""Bind replay continuation to immutable capture content and a logical selection/experiment."""

import hashlib
import json
from datetime import datetime

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import SourceParameter
from tssource.domain.process_source.model import BackendKind, ContinuationKind
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.result import SourceContinuation


def offset_us(origin: datetime, instant: datetime) -> int:
    """Express absolute replay positions as exact origin-relative microseconds."""
    delta = instant - origin
    return (delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds


def cursor(request: SourceRequest, capture_id: str, position_us: int) -> SourceContinuation:
    """Create a native cursor; changing chunk size or read order does not change its binding."""
    points = sorted(request.point_ids)
    selected = hashlib.sha256(
        json.dumps(points, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    logical = [
        1,
        capture_id,
        selected,
        request.origin.isoformat(),
        request.experiment_end.isoformat(),
        request.grid_us,
    ]
    identity = hashlib.sha256(
        json.dumps(logical, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return SourceContinuation(
        BackendKind.REPLAY,
        ContinuationKind.CURSOR,
        identity,
        position_us,
        (SourceParameter("capture_id", capture_id), SourceParameter("selection_hash", selected)),
    )


def validate_cursor(
    request: SourceRequest, capture_id: str, value: SourceContinuation | None
) -> None:
    """Reject another capture, logical experiment, point set or position before yielding rows."""
    if value is not None and value != cursor(
        request, capture_id, offset_us(request.origin, request.window.start)
    ):
        raise SourceError("replay cursor does not match capture, selection or logical position")
