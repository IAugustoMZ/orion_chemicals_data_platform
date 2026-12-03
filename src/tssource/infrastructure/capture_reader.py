"""Verify a completed private archive fully before returning native replayable source data."""

from pathlib import Path
from types import MappingProxyType

from tssource.domain.process_source.capture import (
    EXECUTION_FILE,
    LABELS_FILE,
    MANIFEST_FILE,
    MAX_CAPTURE_BYTES,
    MAX_METADATA_BYTES,
    SAMPLES_FILE,
    CaptureMetadata,
)
from tssource.domain.process_source.capture_samples import ordered_labels, ordered_samples
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.result import CaptureRef, SourceResult
from tssource.infrastructure.capture_metadata_codec import decode_manifest
from tssource.infrastructure.capture_paths import FileStamp, checked, file_stamp, reading
from tssource.infrastructure.capture_read_stream import StoredSamples, json_rows
from tssource.infrastructure.capture_rows import decode_label


def read_manifest(root: Path) -> tuple[CaptureMetadata, CaptureRef, FileStamp]:
    """Read only the fixed bounded completion document; it is not yet accepted data history."""
    folder = checked(root / "truth" / "process-capture", directory=True)
    path = folder / MANIFEST_FILE
    stamp = file_stamp(path, MAX_METADATA_BYTES)
    with reading(path, MAX_METADATA_BYTES, stamp) as file:
        metadata, reference = decode_manifest(file.read(MAX_METADATA_BYTES + 1))
    return metadata, reference, stamp


def _layout(folder: Path, metadata: CaptureMetadata) -> tuple[FileStamp, FileStamp]:
    """Accept only the fixed regular files and enforce the complete archive byte cap."""
    names = {path.name for path in folder.iterdir()}
    required = {SAMPLES_FILE, LABELS_FILE, MANIFEST_FILE}
    if not required <= names or not names <= required | {EXECUTION_FILE}:
        raise SourceError("capture directory contains missing or unsupported files")
    sample_stamp = file_stamp(folder / SAMPLES_FILE, metadata.samples_bytes)
    label_stamp = file_stamp(folder / LABELS_FILE, metadata.labels_bytes)
    if sample_stamp[3] != metadata.samples_bytes or label_stamp[3] != metadata.labels_bytes:
        raise SourceError("capture file size does not match its completed manifest")
    total = (
        sample_stamp[3]
        + label_stamp[3]
        + file_stamp(folder / MANIFEST_FILE, MAX_METADATA_BYTES)[3]
    )
    if EXECUTION_FILE in names:
        total += file_stamp(folder / EXECUTION_FILE, MAX_METADATA_BYTES)[3]
    if total > MAX_CAPTURE_BYTES:
        raise SourceError("capture archive exceeds its approved total byte limit")
    return sample_stamp, label_stamp


def read_capture(root: Path, reference: CaptureRef) -> SourceResult:
    """Verify identity, byte integrity, schema, complete grids and separate event labels."""
    metadata, declared, manifest_stamp = read_manifest(root)
    if reference != declared:
        raise SourceError("capture identity does not match the requested reference")
    folder = root / "truth" / "process-capture"
    sample_stamp, label_stamp = _layout(folder, metadata)
    points = MappingProxyType({point.id: point for point in metadata.contract.points})
    samples = StoredSamples(
        folder / SAMPLES_FILE, metadata.samples_hash, metadata.samples_bytes, sample_stamp, points
    )
    try:
        labels = tuple(
            decode_label(row)
            for row in json_rows(
                folder / LABELS_FILE, metadata.labels_hash, metadata.labels_bytes, label_stamp
            )
        )
    except (ValueError, TypeError, OverflowError, RecursionError) as error:
        raise SourceError("capture label contains invalid native values") from error
    if len(labels) != metadata.label_count:
        raise SourceError("capture label count does not match its completed manifest")
    result = SourceResult(
        metadata.contract,
        metadata.request,
        metadata.provenance,
        metadata.actual,
        samples,
        metadata.sample_count,
        labels,
    )
    if ordered_labels(result) != labels:
        raise SourceError("capture labels are not in canonical logical order")
    for sample in ordered_samples(result):
        # Iteration verifies every row/hash before any native result is exposed to callers.
        del sample
    if file_stamp(folder / MANIFEST_FILE, MAX_METADATA_BYTES) != manifest_stamp:
        raise SourceError("capture manifest changed during data verification")
    return result
