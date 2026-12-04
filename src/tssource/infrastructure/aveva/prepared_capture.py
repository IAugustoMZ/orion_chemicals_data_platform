"""Validate private prepared inputs before any physical session is imported."""

from dataclasses import dataclass
from pathlib import Path

from tssource.domain.process_source.aveva_capability import AvevaFrame
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.point import SourcePoint
from tssource.infrastructure import capture_json as js
from tssource.infrastructure.aveva.native_values import record, sequence
from tssource.infrastructure.aveva.probe_artifacts import file_digest
from tssource.infrastructure.capture_contract_codec import decode_point
from tssource.infrastructure.capture_paths import checked, reading


@dataclass(frozen=True)
class PreparedCapture:
    """Retain verified native bindings, baseline and provenance from a successful probe."""

    folder: Path
    metadata: dict[str, object]
    points: tuple[SourcePoint, ...]
    baseline: AvevaFrame
    assets: dict[Path, str]


def load_prepared(folder: Path) -> PreparedCapture:
    """Reject unsafe, incomplete, changed or unsupported prepared artifacts before mutation."""
    try:
        return _load_prepared(folder)
    except (OSError, KeyError, IndexError, ValueError, TypeError) as error:
        raise SourceError(
            "prepared physical input is missing, malformed or inconsistent"
        ) from error


def _load_prepared(folder: Path) -> PreparedCapture:
    """Decode bounded private documents and preserve typed SourceError failures."""
    checked(folder, directory=True)
    documents: list[dict[str, object]] = []
    for filename in ("prepared.json", "bindings.json"):
        with reading(folder / filename, 2 * 1024 * 1024) as stream:
            documents.append(record(js.document(stream.read())))
    metadata, bindings = documents
    if (
        metadata.get("schema") != 1
        or metadata.get("status") != "complete"
        or metadata.get("baseline_name") != "orion-initial"
        or metadata.get("restore_count") != 2
        or metadata.get("raw_time_unit") != "s"
        or metadata.get("original_unchanged") is not True
        or metadata.get("unrelated_sessions_unchanged") is not True
        or bindings.get("schema") != 1
    ):
        raise SourceError("physical capture requires a completed reviewed capability proof")
    assets = {
        folder / name: file_digest(checked(folder / name, directory=False))
        for name in ("prepared.simx", "prepared.json", "bindings.json")
    }
    if (
        assets[folder / "prepared.simx"] != metadata.get("prepared_sha256")
        or assets[folder / "prepared.simx"] != metadata.get("baseline_sha256")
        or assets[folder / "bindings.json"] != metadata.get("mapping_sha256")
    ):
        raise SourceError("prepared model, baseline or mapping integrity does not match proof")
    points = tuple(
        decode_point({**record(row), "expected_interval_seconds": 1})
        for row in sequence(bindings.get("points"))
    )
    if len(points) != 10 or len({p.id for p in points}) != 10:
        raise SourceError("physical pilot requires the ten reviewed native channels")
    raw = record(sequence(metadata.get("native_frames"))[0])
    frame = AvevaFrame(
        js.number(raw.get("time_seconds")),
        js.number(raw.get("dt_seconds")),
        tuple(js.number(v) for v in sequence(raw.get("values"))),
        (True, True, True),
    )
    status = sequence(raw.get("status"))
    if len(status) != 3 or any(flag is not True for flag in status):
        raise SourceError("prepared baseline status is not confirmed solved")
    if frame.time_seconds != 0 or frame.dt_seconds != 1:
        raise SourceError("prepared baseline does not have a solved one-second zero clock")
    ordered = tuple(sorted(points, key=lambda p: p.id))
    values = {point.id: value for point, value in zip(points, frame.values, strict=True)}
    baseline = AvevaFrame(0, 1, tuple(values[p.id] for p in ordered), frame.status)
    return PreparedCapture(folder, metadata, ordered, baseline, assets)
