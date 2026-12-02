"""Write bounded private probe metadata only after verified physical completion."""

import hashlib
import json
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path

from tssource.domain.process_source.aveva_capability import AvevaFrame
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.point import SourcePoint


def file_digest(path: Path) -> str:
    """Hash an explicitly supplied fictional model or approved runtime/library asset."""
    try:
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    except OSError as error:
        raise SourceError(
            "cannot fingerprint an explicit probe asset",
            operation="fingerprint",
            category="unavailable",
            corrective_action="verify the selected asset and permissions",
        ) from error


def verify_read_only_assets(expected: Mapping[Path, str]) -> None:
    """Reject changed original/runtime/library/code inputs instead of accepting stale proof."""
    if any(file_digest(path) != digest for path, digest in expected.items()):
        raise SourceError("read-only model, code, SDK or library source changed during probe")


def write_probe_artifacts(
    folder: Path,
    metadata: dict[str, object],
    points: tuple[SourcePoint, ...],
    frames: tuple[AvevaFrame, ...],
) -> None:
    """Write point bindings then completion metadata, preserving every prior attempt."""
    bindings = {"schema": 1, "points": [asdict(point) for point in points]}
    encoded = _encode(bindings)
    with (folder / "bindings.json").open("xb") as stream:
        stream.write(encoded)
    completed = {
        **metadata,
        "schema": 1,
        "status": "complete",
        "mapping_sha256": hashlib.sha256(encoded).hexdigest(),
        "native_frames": [asdict(frame) for frame in frames],
    }
    with (folder / "prepared.json").open("xb") as stream:
        stream.write(_encode(completed))


def _encode(value: dict[str, object]) -> bytes:
    """Require finite canonical JSON metadata within the frozen two-MiB limit."""
    raw = (
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    ).encode()
    if len(raw) > 2 * 1024 * 1024:
        raise SourceError("private probe metadata exceeds two MiB")
    return raw


def write_failure(folder: Path, diagnostic: dict[str, object]) -> None:
    """Preserve a safe failure description without an accepted completion manifest."""
    if folder.is_dir():
        with (folder / "failure.json").open("xb") as stream:
            stream.write(_encode(diagnostic))
