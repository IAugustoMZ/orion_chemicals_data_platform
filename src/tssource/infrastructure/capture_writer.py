"""Publish verified bounded capture files with a completed manifest as the final operation."""

import hashlib
import os
import time
from collections.abc import Iterable, Iterator
from contextlib import ExitStack, suppress
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from tssource.domain.process_source.capture import (
    EXECUTION_FILE,
    LABELS_FILE,
    MANIFEST_FILE,
    MAX_CAPTURE_BYTES,
    MAX_METADATA_BYTES,
    MAX_ROW_BYTES,
    SAMPLES_FILE,
    CaptureMetadata,
)
from tssource.domain.process_source.capture_samples import (
    ordered_labels,
    ordered_samples,
    validate_source,
)
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.model import ContinuationKind
from tssource.domain.process_source.result import CaptureRef, SourceResult
from tssource.infrastructure import capture_json as js
from tssource.infrastructure.capture_files import discard, publish, stage, verify
from tssource.infrastructure.capture_metadata_codec import encode_manifest
from tssource.infrastructure.capture_paths import prepare
from tssource.infrastructure.capture_rows import encode_sample


def row_bytes(rows: Iterable[object]) -> Iterator[bytes]:
    """Enforce the per-row byte bound before any JSONL row enters a staging file."""
    for row in rows:
        encoded = js.canonical(row)
        if len(encoded) > MAX_ROW_BYTES:
            raise SourceError("capture JSONL row exceeds the approved byte limit")
        yield encoded


def _state_hash(result: SourceResult) -> str | None:
    """Fingerprint portable native state or physical baseline, never a runtime session handle."""
    state = result.continuation
    if state is not None and state.kind is ContinuationKind.NATIVE:
        return hashlib.sha256(js.canonical(state)).hexdigest()
    return result.provenance.baseline_hash


def _diagnostic(folder: Path, document: dict[str, object], *, replace: bool = False) -> int:
    """Keep measurements and failed-run evidence private and outside canonical capture identity."""
    staged = stage(folder, (js.canonical(document),), MAX_METADATA_BYTES)
    try:
        publish(staged, folder / EXECUTION_FILE, replace_diagnostic=replace)
        return staged.size
    finally:
        discard(staged.path)


def commit_capture(root: Path, result: SourceResult) -> CaptureRef:
    """Verify a complete native source, stage its data, then publish completion exactly once."""
    validate_source(result)
    labels = ordered_labels(result)
    started, wall = time.monotonic(), js.timestamp(datetime.now(UTC))
    folder: Path | None = None
    try:
        folder = prepare(root)
        return _commit_files(folder, result, labels, started, wall)
    except (OSError, SourceError) as error:
        if folder is not None:
            with suppress(OSError, SourceError):
                _diagnostic(
                    folder,
                    {
                        "status": "failed",
                        "operation": "capture",
                        "started_at": wall,
                        "elapsed_seconds": max(0.0, time.monotonic() - started),
                        "error_type": type(error).__name__,
                        "cause": str(error),
                        "source_failure": _source_failure(error),
                    },
                    replace=True,
                )
        if isinstance(error, SourceError) and (
            error.operation != "validate"
            or error.category != "invalid_source"
            or error.known_state != "not_started"
        ):
            raise
        raise SourceError(
            "capture publication failed",
            operation="capture",
            category="invalid_capture",
            known_state="incomplete" if folder else "not_started",
            corrective_action="inspect private diagnostics and select a fresh run directory",
        ) from error


def _source_failure(error: Exception) -> dict[str, str] | None:
    """Retain intervention context without turning an unknown source mutation into a retry hint."""
    if not isinstance(error, SourceError):
        return None
    return {
        "operation": error.operation,
        "category": error.category,
        "known_state": error.known_state,
        "corrective_action": error.corrective_action,
    }


def _commit_files(
    folder: Path,
    result: SourceResult,
    labels: tuple[object, ...],
    started: float,
    wall: str,
) -> CaptureRef:
    """Own staging cleanup and perform no fallible result construction after final publication."""
    if result.actual is None:
        raise SourceError("complete capture requires actual history")
    with ExitStack() as cleanup:
        samples = stage(
            folder, row_bytes(encode_sample(s) for s in ordered_samples(result)), MAX_CAPTURE_BYTES
        )
        cleanup.callback(discard, samples.path)
        events = stage(
            folder, row_bytes(labels), min(MAX_METADATA_BYTES, MAX_CAPTURE_BYTES - samples.size)
        )
        cleanup.callback(discard, events.path)
        metadata = CaptureMetadata(
            result.contract,
            result.request,
            result.provenance,
            result.actual,
            result.sample_count,
            len(labels),
            samples.digest,
            samples.size,
            events.digest,
            events.size,
            _state_hash(result),
        )
        reference, manifest = encode_manifest(metadata)
        completed = stage(folder, (manifest,), MAX_METADATA_BYTES)
        cleanup.callback(discard, completed.path)
        elapsed = max(0.0, time.monotonic() - started)
        diagnostic_size = _diagnostic(
            folder,
            {
                "status": "completed",
                "operation": "capture",
                "started_at": wall,
                "capture_write_seconds": elapsed,
                "capture_write_samples_per_second": result.sample_count / elapsed
                if elapsed
                else None,
                "local_run_directory": str(folder.parent.parent),
                "attempt_id": uuid4().hex,
                "privacy": "Windows inherited user ACL" if os.name == "nt" else "POSIX 0700/0600",
            },
        )
        if samples.size + events.size + completed.size + diagnostic_size > MAX_CAPTURE_BYTES:
            raise SourceError("complete capture exceeds the approved total byte limit")
        for candidate in (samples, events, completed):
            verify(candidate)
        publish(samples, folder / SAMPLES_FILE)
        publish(events, folder / LABELS_FILE)
        publish(completed, folder / MANIFEST_FILE)
        return reference
