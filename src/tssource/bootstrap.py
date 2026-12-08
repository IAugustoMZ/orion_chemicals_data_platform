"""Composition root: the only place that reads the environment and wires adapters.

The command line receives ready-made objects. Application use cases receive ports.
This module supplies benchmark, time, plant, catalogue, process-source and
private-capture adapters.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Mapping
from dataclasses import replace
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tssource.domain.process_source.contract import SourceContract
    from tssource.domain.process_source.provenance import SourceProvenance
    from tssource.domain.process_source.result import SourceResult
    from tssource.infrastructure.aveva.boundary import VendorCalls
    from tssource.infrastructure.aveva.prepared_capture import PreparedCapture

from tssource.application.bench import EventSink, RunBenchmark
from tssource.application.capture import ReplayCapture, WriteCapture
from tssource.application.catalogue import BuildCatalogue
from tssource.application.plant import BuildPlant
from tssource.application.settings import Settings
from tssource.application.synthetic_source import GenerateSynthetic
from tssource.application.time_table import ResolveTimeTable
from tssource.application.timestamp_codec import TimestampCodec
from tssource.domain.benchmark import BenchResult, Format
from tssource.domain.naming.catalogue_builder import CatalogueBuilder
from tssource.domain.plant.builder import PlantBuilder
from tssource.domain.process_source.aveva_capability import AvevaProbeResult
from tssource.domain.time.resolution import LocalResolution
from tssource.domain.time.site_zone import SITE_ZONES, SiteCode
from tssource.infrastructure.catalogue_parquet import CatalogueParquetWriter
from tssource.infrastructure.clock import MonotonicClock
from tssource.infrastructure.naming_draws import SeededDrawSource
from tssource.infrastructure.numpy_source import NumpyBlockSource
from tssource.infrastructure.plant_json import PlantJsonWriter
from tssource.infrastructure.probe import ProcessResourceProbe
from tssource.infrastructure.process_capture import PrivateCaptureStore
from tssource.infrastructure.signal_draws import CounterSignalDraws
from tssource.infrastructure.sinks import JsonlGzipSink, JsonlSink, ParquetSink
from tssource.infrastructure.zoneinfo_resolver import ZoneInfoResolver

_SINKS: dict[Format, tuple[str, type[JsonlGzipSink] | type[JsonlSink] | type[ParquetSink]]] = {
    Format.JSONL_GZIP: ("bench.jsonl.gz", JsonlGzipSink),
    Format.JSONL: ("bench.jsonl", JsonlSink),
    Format.PARQUET: ("bench.parquet", ParquetSink),
}


def build_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Read the settings once.

    Args:
        environ: variables to read; defaults to the process environment.

    Returns:
        The immutable settings.
    """
    return Settings.from_environment(os.environ if environ is None else environ)


def run_bench(
    seconds: int, fmt: Format, seed: int | None = None, out: Path | None = None
) -> BenchResult:
    """Run the throughput spike with real adapters and remove its scratch file afterwards.

    Args:
        seconds: wall-clock seconds to run.
        fmt: serialiser to measure.
        seed: overrides ``TSSOURCE_SEED`` when given.
        out: overrides ``TSSOURCE_OUT`` (the scratch folder) when given.

    Returns:
        The measurements. The scratch file is deleted; only ``bench.json`` (written by the
        caller) stays.
    """
    base = build_settings()
    settings = replace(
        base,
        seed=base.seed if seed is None else seed,
        output_folder=base.output_folder if out is None else out,
    )
    settings.output_folder.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="bench-", dir=settings.output_folder))
    try:
        filename, sink_class = _SINKS[fmt]
        sink: EventSink = sink_class(scratch / filename)
        use_case = RunBenchmark(
            NumpyBlockSource(settings.seed), sink, ProcessResourceProbe(), MonotonicClock()
        )
        return use_case.run(seconds=seconds, seed=settings.seed, fmt=fmt)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def resolve_time_table(site_code: str, requested_date: date) -> tuple[LocalResolution, ...]:
    """Resolve one declared site's 24 local clock hours through the application use case.

    Raises:
        ValueError: ``site_code`` is not one of the declared fictional sites.
    """
    try:
        site = SITE_ZONES[SiteCode(site_code)]
    except ValueError as error:
        allowed = ", ".join(code.value for code in SiteCode)
        raise ValueError(f"unknown site '{site_code}'; choose one of: {allowed}") from error
    return ResolveTimeTable(ZoneInfoResolver()).resolve(site, requested_date)


def build_timestamp_codec() -> TimestampCodec:
    """Wire the timestamp codec with the declared-site resolver used by the CLI."""
    return TimestampCodec(ZoneInfoResolver())


def build_plant_use_case() -> BuildPlant:
    """Wire the deterministic plant builder to the private JSON writer."""
    return BuildPlant(PlantBuilder(), PlantJsonWriter())


def build_catalogue_builder(seed: int) -> CatalogueBuilder:
    """Wire the in-memory catalogue builder to deterministic draw streams."""
    return CatalogueBuilder(SeededDrawSource(seed))


def build_catalogue_use_case(seed: int) -> BuildCatalogue:
    """Wire both deterministic generators with one seed and a Parquet pair writer."""
    return BuildCatalogue(
        seed, PlantBuilder(), build_catalogue_builder(seed), CatalogueParquetWriter()
    )


def build_synthetic_source() -> GenerateSynthetic:
    """Wire the portable reference source without importing or probing vendor resources."""
    return GenerateSynthetic(CounterSignalDraws())


def build_capture_writer(output: Path) -> WriteCapture:
    """Wire original-source publication to one fresh private run destination."""
    return WriteCapture(PrivateCaptureStore(output))


def build_capture_replay(capture: Path) -> ReplayCapture:
    """Wire read-only portable replay without constructing or probing a vendor source."""
    return ReplayCapture(PrivateCaptureStore(capture))


def run_source_capture(
    origin: datetime,
    seconds: int,
    seed: int | None,
    profile: str | None,
    output: Path | None,
) -> dict[str, object]:
    """Wire portable capture with an explicit native request and a fresh private destination."""
    from tssource.application.run_process_source import InvocationUsageError, RunProcessSource
    from tssource.application.source_selection import SelectProcessSource
    from tssource.application.synthetic_source import CAPABILITIES
    from tssource.domain.errors import TssourceError
    from tssource.domain.process_source.contract import SourceContract
    from tssource.domain.process_source.inputs import SyntheticInputs
    from tssource.domain.process_source.model import BackendKind
    from tssource.domain.process_source.request import SourceRequest
    from tssource.domain.process_source.synthetic.profile import CHANNELS, SOURCE_ID
    from tssource.domain.process_source.time import ElapsedUnit, TimeBasis, TimeWindow

    try:
        settings = build_settings()
        inputs = SyntheticInputs(
            settings.seed if seed is None else seed, profile or "reference-v1"
        )
        end = origin + timedelta(seconds=seconds)
    except (TssourceError, OverflowError) as error:
        raise InvocationUsageError("invalid generation inputs or settings") from error
    points = tuple(channel.point for channel in CHANNELS)
    request = SourceRequest(
        BackendKind.SYNTHETIC,
        origin,
        end,
        TimeWindow(origin, end),
        1_000_000,
        tuple(p.id for p in points),
        inputs,
    )
    contract = SourceContract(SOURCE_ID, points, TimeBasis(origin, ElapsedUnit.SECONDS))
    destination = fresh_source_output(output)
    operation = RunProcessSource(
        SelectProcessSource({BackendKind.SYNTHETIC: build_synthetic_source})
    )
    summary = operation.execute(request, contract, CAPABILITIES, build_capture_writer(destination))
    summary["operation"] = "capture"
    summary["capture_path"] = str(destination / "truth/process-capture")
    return summary


def fresh_source_output(output: Path | None) -> Path:
    """Choose a fresh child of the configured parent without precreating a capture directory."""
    import uuid

    return (
        output
        if output is not None
        else build_settings().output_folder / ("source-" + uuid.uuid4().hex)
    )


def run_source_probe(sdk_root: Path, model: Path, output: Path) -> dict[str, object]:
    """Derive the installed example root only from the explicitly selected model path."""
    from tssource.domain.process_source.errors import SourceError
    from tssource.infrastructure.aveva.prepared_capture import load_prepared

    model = model.absolute()
    if len(model.parents) < 4:
        raise SourceError("model must belong to the installed example tree")
    installation = model.parents[3]
    if not (installation / "Scripting/DotNetFwk/SimCentral.Client.Auto.dll").is_file():
        raise SourceError("selected installed example tree has no matching APS runtime")
    result = run_aveva_probe(sdk_root, installation, model, output)
    prepared = load_prepared(output)
    return {
        "operation": "probe",
        "status": "complete",
        "requested_backend": "aveva",
        "effective_backend": "aveva",
        "prepared_sha256": result.prepared_sha256,
        "prepared_path": str(output),
        "model_id": "g2-deethanizer",
        "model_hash": prepared.metadata["model_sha256"],
        "mapping_hash": prepared.metadata["mapping_sha256"],
        "baseline_id": "orion-initial",
        "baseline_hash": prepared.metadata["baseline_sha256"],
        "point_count": len(prepared.points),
        "runtime": prepared.metadata["runtime"],
        "physical_acceptance": "passed",
        "acceptance": {"portable": "not_run", "licensed_physical": "passed"},
    }


def run_source_physical_capture(
    sdk_root: Path,
    installation: Path,
    prepared: Path,
    output: Path | None,
    origin: datetime,
) -> dict[str, object]:
    """Select licensed capture explicitly and project measured results without native rows."""
    destination = fresh_source_output(output)
    report = run_aveva_capture(sdk_root, installation, prepared, destination, origin)
    from dataclasses import asdict

    from tssource.infrastructure.capture_reader import read_manifest

    metadata, reference, _ = read_manifest(destination / "run-1")
    return {
        **asdict(metadata.provenance),
        **report,
        "operation": "capture",
        "requested_backend": "aveva",
        "effective_backend": "aveva",
        "origin_backend": "aveva",
        "capture_id": reference.capture_id,
        "point_count": len(metadata.request.point_ids),
        "sample_count": metadata.sample_count,
        "label_count": metadata.label_count,
        "requested_history": {
            "start": metadata.request.window.start.isoformat(),
            "end": metadata.request.window.end.isoformat(),
        },
        "actual_history": {
            "start": metadata.actual.start.isoformat(),
            "end": metadata.actual.end.isoformat(),
        },
        "capture_path": str(destination / "run-1/truth/process-capture"),
        "acceptance": {"portable": "not_run", "licensed_physical": "passed"},
        "report_path": str(destination / "truth/aveva-pilot/report.json"),
    }


def run_source_replay(
    capture: Path,
    start: datetime | None,
    seconds: int | None,
    points: tuple[str, ...],
) -> dict[str, object]:
    """Read a bounded manifest, validate the complete archive, and consume only actual history."""
    from dataclasses import replace

    from tssource.application.run_process_source import InvocationUsageError, RunProcessSource
    from tssource.application.source_selection import SelectProcessSource
    from tssource.domain.process_source.capabilities import SourceCapabilities
    from tssource.domain.process_source.contract import HistoryKind, SourceLimits
    from tssource.domain.process_source.errors import SourceError
    from tssource.domain.process_source.inputs import ReplayInputs
    from tssource.domain.process_source.model import BackendKind, ContinuationKind, SourceOperation
    from tssource.domain.process_source.request import SourceRequest
    from tssource.domain.process_source.time import TimeWindow
    from tssource.infrastructure.capture_reader import read_manifest

    root = (
        capture.parent.parent
        if capture.name == "process-capture" and capture.parent.name == "truth"
        else capture
    )
    metadata, reference, _ = read_manifest(root)
    origin = metadata.request.origin
    beginning = metadata.actual.start if start is None else start
    try:
        end = metadata.actual.end if seconds is None else beginning + timedelta(seconds=seconds)
        request = SourceRequest(
            BackendKind.REPLAY,
            origin,
            max(end, metadata.request.experiment_end),
            TimeWindow(beginning, end),
            metadata.request.grid_us,
            points or metadata.request.point_ids,
            ReplayInputs(reference.capture_id),
            SourceOperation.REPLAY,
        )
    except (SourceError, OverflowError) as error:
        raise InvocationUsageError("invalid replay bounds or selection") from error
    contract = replace(
        metadata.contract,
        points=tuple(p for p in metadata.contract.points if p.id in metadata.request.point_ids),
        limits=SourceLimits(),
        history_kind=HistoryKind.RECORDED,
        available_history=metadata.actual,
    )
    capabilities = SourceCapabilities(
        BackendKind.REPLAY, (SourceOperation.REPLAY,), (request.grid_us,), ContinuationKind.CURSOR
    )
    operation = RunProcessSource(
        SelectProcessSource({BackendKind.REPLAY: lambda: build_capture_replay(root)})
    )
    summary = operation.execute(request, contract, capabilities)
    summary["capture_path"] = str(root / "truth/process-capture")
    return summary


def run_aveva_probe(
    sdk_root: Path, installation: Path, model: Path, output: Path
) -> AvevaProbeResult:
    """Explicitly wire and run the optional Windows proof; portable startup never calls it.

    Roots must be trusted local assets. Output must be fresh. No environment discovery,
    automatic simulator startup, fallback or proprietary asset installation happens here.
    """
    import time

    from tssource.application.aveva_capabilities import InspectAveva
    from tssource.domain.process_source.errors import SourceError
    from tssource.infrastructure.aveva.boundary import SdkBoundary
    from tssource.infrastructure.aveva.fingerprints import probe_fingerprints
    from tssource.infrastructure.aveva.owned_model import read_model_xml
    from tssource.infrastructure.aveva.session import SdkSession

    started = time.monotonic()
    if output.exists():
        raise SourceError("AVEVA probe requires a fresh output directory")
    read_model_xml(model)
    fingerprints, assets = probe_fingerprints(sdk_root, installation)
    boundary = SdkBoundary(sdk_root, installation / "Scripting/DotNetFwk")
    session = SdkSession(
        boundary,
        model,
        output,
        {**boundary.identity, **fingerprints},
        deadline=started + 480,
        read_only_assets=assets,
    )
    detach = False
    try:
        result = InspectAveva(session).run()
        session.close_completed()
        detach = True
        return result
    except SourceError as error:
        detach = session.retain_failure(error)
        raise
    except OSError as error:
        failure = SourceError(
            "private probe artifact could not be preserved",
            operation="preserve",
            category="artifact_error",
            known_state="outcome_unknown",
            corrective_action="inspect the retained owned proof and output permissions",
        )
        detach = session.retain_failure(failure)
        raise failure from error
    finally:
        if detach:
            boundary.disconnect()


def run_aveva_capture(
    sdk_root: Path, installation: Path, prepared_folder: Path, output: Path, origin: datetime
) -> dict[str, object]:
    """Run two fresh baseline pilots and preserve measured repeatability privately.

    This explicit workstation operation requires prepared artifacts from the reviewed probe.
    Each physical pilot has the frozen 1,800-second bound. No source CLI is added by card 05.
    """
    from tssource.domain.process_source.errors import SourceError
    from tssource.domain.process_source.repeatability import compare_physical_runs
    from tssource.infrastructure.aveva.boundary import SdkBoundary
    from tssource.infrastructure.aveva.capture_evidence import (
        capture_metadata,
        private_document,
    )
    from tssource.infrastructure.aveva.fingerprints import probe_fingerprints
    from tssource.infrastructure.aveva.native_values import record
    from tssource.infrastructure.aveva.prepared_capture import load_prepared
    from tssource.infrastructure.aveva.probe_artifacts import verify_read_only_assets
    from tssource.infrastructure.capture_paths import checked

    prepared = load_prepared(prepared_folder)
    fingerprints, assets = probe_fingerprints(sdk_root, installation)
    recorded = record(prepared.metadata["runtime"])
    if any(recorded.get(key) != value for key, value in fingerprints.items()):
        raise SourceError("prepared capability proof is stale for the selected adapter/libraries")
    contract, provenance = capture_metadata(prepared, origin)
    checked(output, directory=True)
    if output.exists():
        raise SourceError("physical pilot requires a fresh output directory")
    evidence = output / "truth/aveva-pilot"
    evidence.mkdir(mode=0o700, parents=True)
    boundary = SdkBoundary(sdk_root, installation / "Scripting/DotNetFwk")
    if any(recorded.get(key) != value for key, value in boundary.identity.items()):
        boundary.disconnect()
        raise SourceError("prepared SDK/runtime identity changed; repeat the capability proof")
    detach = True
    try:
        runs = [
            _capture_aveva_once(boundary, prepared, contract, provenance, output, number)
            for number in (1, 2)
        ]
        difference = compare_physical_runs(runs[0][0], runs[1][0])
        verify_read_only_assets(assets)
        report: dict[str, object] = {
            "status": "complete",
            "repeatability": "passed",
            "analog_atol": 1e-6,
            "analog_rtol": 1e-6,
            "largest_absolute_difference": difference,
            "runs": [run[1] for run in runs],
            "physical_acceptance": "passed",
        }
        private_document(evidence / "report.json", report)
        return report
    except SourceError as error:
        detach = error.known_state != "outcome_unknown"
        private_document(evidence / "failure.json", {"status": "failed", "cause": str(error)})
        raise
    finally:
        if detach:
            boundary.disconnect()


def _capture_aveva_once(
    boundary: VendorCalls,
    prepared: PreparedCapture,
    contract: SourceContract,
    provenance: SourceProvenance,
    output: Path,
    number: int,
) -> tuple[SourceResult, dict[str, object]]:
    """Wire one owned run and publish samples only after successful source completion."""
    import time

    from tssource.application.aveva_capture import CaptureAveva
    from tssource.domain.process_source.errors import SourceError
    from tssource.domain.process_source.inputs import AvevaInputs
    from tssource.domain.process_source.model import BackendKind, SourceOperation
    from tssource.domain.process_source.request import SourceRequest
    from tssource.domain.process_source.time import TimeWindow
    from tssource.infrastructure.aveva.capture_evidence import (
        measured_capture,
        private_document,
        session_record,
    )
    from tssource.infrastructure.aveva.capture_session import CaptureSession

    started = time.monotonic()
    evidence = output / "truth/aveva-pilot"
    session = CaptureSession(boundary, prepared, evidence / f"owned-{number}", started + 1800)
    origin = contract.time_basis.origin
    end = origin + timedelta(seconds=3600)
    request = SourceRequest(
        BackendKind.AVEVA,
        origin,
        end,
        TimeWindow(origin, end),
        1000000,
        tuple(p.id for p in contract.points),
        AvevaInputs("g2-deethanizer", "orion-initial"),
        SourceOperation.CAPTURE,
    )
    try:
        result = CaptureAveva(session, contract, provenance).execute(request)
        destination = output / f"run-{number}"
        reference = build_capture_writer(destination).execute(result)
        measurement = measured_capture(destination, time.monotonic() - started)
        measurement["capture_id"] = reference.capture_id
        private_document(
            evidence / f"run-{number}.json", {**session_record(session), **measurement}
        )
        return result, measurement
    except (SourceError, OSError) as error:
        cleanup = session.stop_failed()
        private_document(
            evidence / f"run-{number}-failure.json",
            {**session_record(session), "cause": str(error), "cleanup": cleanup},
        )
        raise SourceError(
            "physical pilot failed; inspect the retained private diagnostics",
            operation="capture",
            category="incomplete",
            known_state="owned_idle_confirmed" if cleanup["idle"] else "outcome_unknown",
            corrective_action="inspect retained diagnostics and confirm owned state before retry",
        ) from error
