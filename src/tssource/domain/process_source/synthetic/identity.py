"""Bind state and private events to logical experiments rather than execution slices."""

import hashlib
import json
from datetime import timedelta

from tssource.domain.process_source.inputs import SourceParameter, SyntheticInputs
from tssource.domain.process_source.observation import ProcessLabel
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.synthetic.profile import CHANNELS, SOURCE_ID
from tssource.domain.process_source.time import TimeWindow


def profile_hash() -> str:
    """Identify the frozen numerical/metadata table independently of logical experiments."""
    return hashlib.sha256(("reference-v1/schema-1:" + repr(CHANNELS)).encode("utf-8")).hexdigest()


def configuration_hash(request: SourceRequest, inputs: SyntheticInputs) -> str:
    """Bind the full frozen profile, origin, logical end and seed, excluding read selection."""
    encoded = json.dumps(
        [
            1,
            profile_hash(),
            request.origin.isoformat(),
            request.experiment_end.isoformat(),
            request.grid_us,
            inputs.seed,
            inputs.profile_id,
        ],
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def process_labels(request: SourceRequest) -> tuple[ProcessLabel, ...]:
    """Emit each fixed event only in its onset slice, retaining its full clipped interval."""
    labels = []
    for start, end, kind, amount, unit in (
        (900, 2700, "shared-input-step", 1.0, "1"),
        (1800, 3600, "flow-setpoint-step", 10.0, "m3/h"),
    ):
        beginning = request.origin + timedelta(seconds=start)
        ending = min(request.experiment_end, request.origin + timedelta(seconds=end))
        if not request.window.start <= beginning < request.window.end:
            continue
        points = tuple(
            c.point.id for c in CHANNELS if (c.gain if start == 900 else c.setpoint_gain) != 0
        )
        points += (CHANNELS[-1].point.id,)
        identity = json.dumps(
            [1, SOURCE_ID, kind, points, beginning.isoformat(), ending.isoformat(), amount, unit],
            separators=(",", ":"),
        )
        labels.append(
            ProcessLabel(
                hashlib.sha256(identity.encode("utf-8")).hexdigest(),
                points,
                kind,
                TimeWindow(beginning, ending),
                (SourceParameter("amount", amount), SourceParameter("unit", unit)),
                beginning,
                beginning,
            )
        )
    return tuple(labels)
