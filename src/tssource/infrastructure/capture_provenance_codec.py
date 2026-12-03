"""Decode original generation metadata without inferring a seed or replacing physical origin."""

from dataclasses import fields

from tssource.domain.process_source.model import BackendKind
from tssource.domain.process_source.provenance import SourceProvenance
from tssource.infrastructure import capture_json as js


def decode_provenance(value: object) -> SourceProvenance:
    """Validate native versions, identities, hashes and backend-specific reproduction inputs."""
    row = js.record(value, tuple(field.name for field in fields(SourceProvenance)))
    return SourceProvenance(
        BackendKind(js.text(row["requested_backend"])),
        BackendKind(js.text(row["effective_backend"])),
        BackendKind(js.text(row["origin_backend"])),
        js.text(row["generator_version"]),
        js.text(row["runtime_version"]),
        profile_id=js.optional_text(row["profile_id"]),
        model_id=js.optional_text(row["model_id"]),
        model_hash=js.optional_text(row["model_hash"]),
        mapping_hash=js.optional_text(row["mapping_hash"]),
        baseline_id=js.optional_text(row["baseline_id"]),
        baseline_hash=js.optional_text(row["baseline_hash"]),
        seed=js.optional_integer(row["seed"]),
        capture_id=js.optional_text(row["capture_id"]),
        versions=js.parameters(row["versions"]),
    )
