"""Keep private pilot measurements, permitted native recordings and code identity separate."""

import ast
import hashlib
import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.inputs import SourceParameter
from tssource.domain.process_source.model import BackendKind
from tssource.domain.process_source.provenance import SourceProvenance
from tssource.domain.process_source.time import ElapsedUnit, TimeBasis
from tssource.infrastructure import capture_json as js
from tssource.infrastructure.aveva.capture_session import CaptureSession
from tssource.infrastructure.aveva.native_values import record
from tssource.infrastructure.aveva.prepared_capture import PreparedCapture
from tssource.infrastructure.aveva.probe_artifacts import file_digest
from tssource.infrastructure.capture_paths import checked


def capture_code_digest() -> str:
    """Fingerprint the current physical pipeline without paths, wall times or host assets."""
    package = Path(__file__).resolve().parents[2]
    files = [
        *sorted((package / "domain/process_source").glob("*.py")),
        *sorted((package / "infrastructure/aveva").glob("*.py")),
        *sorted((package / "infrastructure").glob("capture*.py")),
        package / "infrastructure/process_capture.py",
        package / "application/aveva_capture.py",
        package / "application/process_source.py",
    ]
    values = {
        p.relative_to(package).as_posix(): hashlib.sha256(
            p.read_text(encoding="utf-8").encode()
        ).hexdigest()
        for p in files
    }
    wiring = (package / "bootstrap.py").read_text(encoding="utf-8")
    for node in ast.parse(wiring).body:
        if isinstance(node, ast.FunctionDef) and node.name in (
            "run_aveva_capture",
            "_capture_aveva_once",
        ):
            values["bootstrap.py:" + node.name] = hashlib.sha256(
                (ast.get_source_segment(wiring, node) or "").encode()
            ).hexdigest()
    return hashlib.sha256(js.canonical(values)).hexdigest()


def capture_metadata(
    prepared: PreparedCapture, origin: datetime
) -> tuple[SourceContract, SourceProvenance]:
    """Map verified preparation facts to native capture contracts without inventing units."""
    data = prepared.metadata
    runtime = record(data["runtime"])
    contract = SourceContract(
        "aveva:g2-deethanizer", prepared.points, TimeBasis(origin, ElapsedUnit.SECONDS)
    )
    provenance = SourceProvenance(
        BackendKind.AVEVA,
        BackendKind.AVEVA,
        BackendKind.AVEVA,
        "aveva-pilot-v1",
        js.text(data["product_version"]),
        model_id="g2-deethanizer",
        model_hash=js.text(data["model_sha256"]),
        mapping_hash=js.text(data["mapping_sha256"]),
        baseline_id="orion-initial",
        baseline_hash=js.text(data["baseline_sha256"]),
        versions=tuple(
            SourceParameter(key, js.native(value)) for key, value in sorted(runtime.items())
        )
        + (
            SourceParameter("capture_adapter_sha256", capture_code_digest()),
            SourceParameter(
                "loaded_libraries",
                tuple(
                    js.canonical(v).decode().strip() for v in js.array(data["loaded_libraries"])
                ),
            ),
        ),
    )
    return contract, provenance


def private_document(path: Path, value: object) -> None:
    """Exclusively create bounded private diagnostics without overwriting a prior attempt."""
    checked(path, directory=False)
    raw = js.canonical(value)
    if len(raw) > 2 * 1024 * 1024:
        from tssource.domain.process_source.errors import SourceError

        raise SourceError("physical pilot diagnostic exceeds its bounded recording size")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags, 0o600), "wb") as stream:
        stream.write(raw)


def session_record(session: CaptureSession) -> dict[str, object]:
    """Keep actual native frames and input confirmations apart from canonical samples."""
    return {
        "owned_target": session.access.name,
        "completed": session.completed,
        "frames": [asdict(frame) for frame in session.frames],
        "interventions": session.interventions,
    }


def measured_capture(root: Path, elapsed: float) -> dict[str, object]:
    """Measure the accepted files directly; no projection or wall-time source clock is used."""
    folder = root / "truth/process-capture"
    sizes = {
        name: (folder / name).stat().st_size
        for name in ("samples.jsonl", "process-labels.jsonl", "manifest.json")
    }
    return {
        "status": "complete",
        "elapsed_seconds": elapsed,
        "simulated_seconds": 3600,
        "samples": 36000,
        "samples_per_second": 36000 / elapsed,
        "bytes": sizes,
        "capture_root": str(root),
        "manifest_sha256": file_digest(folder / "manifest.json"),
    }
