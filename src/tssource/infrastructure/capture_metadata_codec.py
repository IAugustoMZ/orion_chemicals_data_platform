"""Bind closed schema-1 manifests to canonical native metadata and exact data-file hashes."""

import hashlib

from tssource.domain.process_source.capture import LABELS_FILE, SAMPLES_FILE, CaptureMetadata
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.result import CaptureRef
from tssource.infrastructure import capture_json as js
from tssource.infrastructure.capture_contract_codec import decode_contract, encode_contract
from tssource.infrastructure.capture_provenance_codec import decode_provenance
from tssource.infrastructure.capture_request_codec import decode_request, encode_request


def payload(metadata: CaptureMetadata) -> dict[str, object]:
    """Describe reproducible content only; runtime diagnostics and paths are separate files."""
    return {
        "schema_version": 1,
        "status": "completed",
        "contract": encode_contract(metadata.contract),
        "request": encode_request(metadata.request),
        "provenance": metadata.provenance,
        "actual": metadata.actual,
        "sample_count": metadata.sample_count,
        "label_count": metadata.label_count,
        "state_hash": metadata.state_hash,
        "files": {
            SAMPLES_FILE: {"sha256": metadata.samples_hash, "bytes": metadata.samples_bytes},
            LABELS_FILE: {"sha256": metadata.labels_hash, "bytes": metadata.labels_bytes},
        },
    }


def encode_manifest(metadata: CaptureMetadata) -> tuple[CaptureRef, bytes]:
    """Hash the canonical payload excluding its own ID, then encode the final completion."""
    content = payload(metadata)
    reference = CaptureRef(hashlib.sha256(js.canonical(content)).hexdigest())
    return reference, js.canonical({**content, "capture_id": reference.capture_id})


def decode_manifest(data: bytes) -> tuple[CaptureMetadata, CaptureRef]:
    """Reject ambiguous schemas, unsafe file references and self-inconsistent capture identity."""
    try:
        row = js.record(
            js.document(data),
            (
                "schema_version",
                "status",
                "contract",
                "request",
                "provenance",
                "actual",
                "sample_count",
                "label_count",
                "state_hash",
                "files",
                "capture_id",
            ),
        )
        if js.integer(row["schema_version"]) != 1 or js.text(row["status"]) != "completed":
            raise SourceError("capture manifest is not a supported completed schema")
        files = js.record(row["files"], (SAMPLES_FILE, LABELS_FILE))
        samples = js.record(files[SAMPLES_FILE], ("sha256", "bytes"))
        labels = js.record(files[LABELS_FILE], ("sha256", "bytes"))
        metadata = CaptureMetadata(
            decode_contract(row["contract"]),
            decode_request(row["request"]),
            decode_provenance(row["provenance"]),
            js.window(row["actual"]),
            js.integer(row["sample_count"]),
            js.integer(row["label_count"]),
            js.text(samples["sha256"]),
            js.integer(samples["bytes"]),
            js.text(labels["sha256"]),
            js.integer(labels["bytes"]),
            js.optional_text(row["state_hash"]),
        )
        reference, expected = encode_manifest(metadata)
        if js.text(row["capture_id"]) != reference.capture_id or expected != data:
            raise SourceError("capture manifest identity does not match its canonical payload")
        return metadata, reference
    except (ValueError, TypeError, OverflowError, RecursionError) as error:
        raise SourceError("capture manifest contains invalid native values") from error
