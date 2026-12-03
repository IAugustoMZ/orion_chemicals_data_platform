"""Prove private completion, integrity and exact portable replay against real capture files."""

import builtins
import hashlib
import json
import os
import stat
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TypeAlias

import pytest

from tssource.bootstrap import build_capture_replay, build_capture_writer, build_synthetic_source
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import ReplayInputs, SyntheticInputs
from tssource.domain.process_source.model import BackendKind, SourceOperation, SourceStatus
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.result import CaptureRef, SourceResult
from tssource.domain.process_source.synthetic.profile import ReferenceProcessProfile
from tssource.domain.process_source.time import TimeWindow

ORIGIN = datetime(2026, 1, 1, tzinfo=UTC)
IDS = tuple(c.point.id for c in ReferenceProcessProfile().channels)
HourCapture: TypeAlias = tuple[Path, CaptureRef, SourceResult]


def generated(seconds: int = 60, seed: int = 17) -> SourceResult:
    """Supply a complete native generation result, including overlapping labels at one hour."""
    end = ORIGIN + timedelta(seconds=seconds)
    request = SourceRequest(
        BackendKind.SYNTHETIC,
        ORIGIN,
        end,
        TimeWindow(ORIGIN, end),
        1_000_000,
        IDS,
        SyntheticInputs(seed),
    )
    return build_synthetic_source().execute(request)


def replay_request(
    reference: CaptureRef,
    start: int = 0,
    end: int = 3600,
    duration: int = 3600,
    points: tuple[str, ...] = IDS,
) -> SourceRequest:
    """Separate a requested replay experiment from its current execution slice."""
    return SourceRequest(
        BackendKind.REPLAY,
        ORIGIN,
        ORIGIN + timedelta(seconds=duration),
        TimeWindow(ORIGIN + timedelta(seconds=start), ORIGIN + timedelta(seconds=end)),
        1_000_000,
        points,
        ReplayInputs(reference.capture_id),
        SourceOperation.REPLAY,
    )


def capture_folder(root: Path) -> Path:
    """Address the fixed approved private location without consulting a manifest path."""
    return root / "truth" / "process-capture"


def canonical(document: object) -> bytes:
    """Independently encode the reviewed canonical JSON/LF representation for hash checks."""
    return (
        json.dumps(
            document, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        )
        + "\n"
    ).encode("utf-8")


def reseal(root: Path) -> None:
    """Repair checksums after deliberate semantic corruption to exercise schema validation."""
    folder = capture_folder(root)
    manifest = json.loads((folder / "manifest.json").read_bytes())
    for name in ("samples.jsonl", "process-labels.jsonl"):
        data = (folder / name).read_bytes()
        manifest["files"][name]["sha256"] = hashlib.sha256(data).hexdigest()
        manifest["files"][name]["bytes"] = len(data)
    manifest.pop("capture_id")
    manifest["capture_id"] = hashlib.sha256(canonical(manifest)).hexdigest()
    (folder / "manifest.json").write_bytes(canonical(manifest))


def saved(root: Path) -> tuple[CaptureRef, SourceResult]:
    """Publish one small source for destructive negative cases in independent directories."""
    source = generated()
    return build_capture_writer(root).execute(source), source


@pytest.fixture(scope="module")
def hour(tmp_path_factory: pytest.TempPathFactory) -> HourCapture:
    """Share an immutable one-hour ten-channel capture across read-only acceptance checks."""
    root = tmp_path_factory.mktemp("process-capture") / "run"
    source = generated(3600)
    reference = build_capture_writer(root).execute(source)
    return root, reference, source


@pytest.mark.ac("PBI-005-04:AC1")
def test_manifest_reconciles_canonical_files_and_native_source(hour: HourCapture) -> None:
    """Recompute byte fingerprints and reconcile declared coverage, counts and provenance."""
    root, reference, source = hour
    folder = capture_folder(root)
    manifest_bytes = (folder / "manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    assert manifest["schema_version"] == 1 and manifest["status"] == "completed"
    assert manifest["sample_count"] == 36000 and manifest["label_count"] == 2
    assert manifest["provenance"]["origin_backend"] == "synthetic"
    assert manifest["provenance"]["seed"] == 17
    assert manifest["actual"]["start"] == "2026-01-01T00:00:00.000000Z"
    assert manifest["actual"]["end"] == "2026-01-01T01:00:00.000000Z"
    assert manifest_bytes == canonical(manifest)
    payload = {key: value for key, value in manifest.items() if key != "capture_id"}
    assert reference.capture_id == hashlib.sha256(canonical(payload)).hexdigest()
    rows = []
    for name in ("samples.jsonl", "process-labels.jsonl"):
        data = (folder / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == manifest["files"][name]["sha256"]
        assert len(data) == manifest["files"][name]["bytes"]
        for line in data.splitlines(keepends=True):
            assert line == canonical(json.loads(line)) and len(line) <= 16 * 1024
            if name == "samples.jsonl":
                rows.append(json.loads(line))
    keys = [(row["utc"], row["point_id"]) for row in rows]
    assert keys == sorted(keys) and len(set(keys)) == 36000
    result = build_capture_replay(root).execute(replay_request(reference))
    expected = sorted(source.samples, key=lambda s: (s.instant.utc, s.point.id))
    assert list(result.samples) == expected
    assert result.labels == source.labels


@pytest.mark.ac("PBI-005-04:AC2")
def test_identity_excludes_output_paths_and_execution_timing(tmp_path: Path) -> None:
    """The same logical source yields identical accepted bytes in independent destinations."""
    source = generated()
    first, second = tmp_path / "first", tmp_path / "second"
    left = build_capture_writer(first).execute(source)
    right = build_capture_writer(second).execute(source)
    assert left == right
    for name in ("samples.jsonl", "process-labels.jsonl", "manifest.json"):
        assert (capture_folder(first) / name).read_bytes() == (
            capture_folder(second) / name
        ).read_bytes()
    assert (capture_folder(first) / "execution.json").read_bytes() != (
        capture_folder(second) / "execution.json"
    ).read_bytes()


@pytest.mark.ac("PBI-005-04:AC4")
def test_partitions_selection_order_and_restored_cursor_match_exactly(hour: HourCapture) -> None:
    """Joining restored replay slices preserves native values and one label per event."""
    root, reference, _ = hour
    replay = build_capture_replay(root)
    selected = (IDS[-1], IDS[0], IDS[7], IDS[-2])
    whole = replay.execute(replay_request(reference, points=selected))
    rows, labels, state = [], [], None
    for start, end in ((0, 1000), (1000, 2200), (2200, 3600)):
        result = replay.execute(
            replay_request(reference, start, end, points=selected[::-1]), state
        )
        rows.extend(result.samples)
        labels.extend(result.labels)
        assert result.continuation is not None
        state = replace(result.continuation, values=tuple(result.continuation.values))
    assert rows == list(whole.samples) and tuple(labels) == whole.labels
    assert state == whole.continuation
    assert type(next(s.value for s in rows if s.point.id == IDS[-1])) is bool
    assert type(next(s.value for s in rows if s.point.id == IDS[-2])) is int


@pytest.mark.ac("PBI-005-04:AC5")
def test_six_hour_request_returns_only_recorded_hour_and_honest_end(hour: HourCapture) -> None:
    """A short capture cannot fabricate observations to fill a longer request."""
    root, reference, _ = hour
    replay = build_capture_replay(root)
    result = replay.execute(replay_request(reference, end=21600, duration=21600))
    assert result.status is SourceStatus.END_OF_HISTORY and result.sample_count == 36000
    assert result.actual == TimeWindow(ORIGIN, ORIGIN + timedelta(hours=1))
    assert len(list(result.samples)) == 36000
    after = replay.execute(
        replay_request(reference, start=3600, end=21600, duration=21600), result.continuation
    )
    assert after.status is SourceStatus.END_OF_HISTORY and after.actual is None
    assert after.sample_count == 0 and list(after.samples) == [] and after.labels == ()


@pytest.mark.ac("PBI-005-04:AC5")
def test_replay_query_limits_are_independent_of_original_extraction_caps(
    hour: HourCapture,
    tmp_path: Path,
) -> None:
    """A one-hour source extraction cap must not forbid a valid six-hour local history query."""
    from tssource.domain.process_source.contract import SourceLimits

    _, _, source = hour
    contract = replace(
        source.contract, limits=SourceLimits(max_duration_us=3_600_000_000, max_samples=36000)
    )
    root = tmp_path / "tight-source"
    reference = build_capture_writer(root).execute(replace(source, contract=contract))
    result = build_capture_replay(root).execute(
        replay_request(reference, end=21600, duration=21600)
    )
    assert result.status is SourceStatus.END_OF_HISTORY and len(list(result.samples)) == 36000
    assert result.contract.limits == SourceLimits()
    manifest = json.loads((capture_folder(root) / "manifest.json").read_bytes())
    assert manifest["contract"]["limits"]["max_duration_us"] == 3_600_000_000
    assert manifest["contract"]["limits"]["max_samples"] == 36000


@pytest.mark.ac("PBI-005-04:AC6")
def test_replay_preserves_original_backend_hash_and_null_scan_expectations(
    hour: HourCapture,
) -> None:
    """Replay identifies stored generation and records history without relabelling physics."""
    root, reference, source = hour
    result = build_capture_replay(root).execute(replay_request(reference, end=10))
    assert result.provenance.requested_backend is BackendKind.REPLAY
    assert result.provenance.origin_backend is BackendKind.SYNTHETIC
    assert result.provenance.model_hash == source.provenance.model_hash
    assert result.provenance.capture_id == reference.capture_id
    assert result.contract.history_kind.value == "recorded"
    assert result.contract.available_history == source.actual
    samples = list(result.samples)
    assert all(
        s.point.expected_interval_seconds is None
        for s in samples
        if s.point.id in (IDS[7], IDS[8], IDS[9])
    )
    assert all(not hasattr(s, "parameters") for s in samples)


@pytest.mark.ac("PBI-005-04:AC7")
def test_private_capture_leaves_consumer_bytes_unchanged(tmp_path: Path) -> None:
    """Keep answers under truth and preserve a sibling consumer catalogue during replay."""
    catalog = tmp_path / "catalog" / "tags.parquet"
    catalog.parent.mkdir()
    catalog.write_bytes(b"existing-consumer-catalogue")
    original = catalog.read_bytes()
    root = tmp_path / "capture-run"
    reference, _ = saved(root)
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    list(build_capture_replay(root).execute(replay_request(reference, end=60)).samples)
    assert before == {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert catalog.read_bytes() == original
    assert all(path.parts[:2] == ("truth", "process-capture") for path in before)
    if os.name != "nt":
        assert all(stat.S_IMODE(p.stat().st_mode) == 0o600 for p in root.rglob("*") if p.is_file())
        assert all(
            stat.S_IMODE(p.stat().st_mode) == 0o700 for p in (root, *root.rglob("*")) if p.is_dir()
        )


@pytest.mark.ac("PBI-005-04:AC8")
def test_cursor_rejects_another_capture_selection_or_position(hour: HourCapture) -> None:
    """Reject incompatible native cursors before exposing any replay samples."""
    root, reference, _ = hour
    replay = build_capture_replay(root)
    state = replay.execute(replay_request(reference, end=10)).continuation
    assert state is not None
    for changed in (
        replace(state, configuration_hash="0" * 64),
        replace(state, position_us=9_000_000),
        replace(state, values=()),
    ):
        with pytest.raises(SourceError):
            replay.execute(replay_request(reference, 10, 20), changed)
    with pytest.raises(SourceError):
        replay.execute(replay_request(reference, 10, 20, points=(IDS[0],)), state)
    with pytest.raises(SourceError):
        replay.execute(replay_request(CaptureRef("0" * 64), 10, 20), state)


@pytest.mark.ac("PBI-005-04:AC3")
@pytest.mark.parametrize("damage", ["missing-manifest", "truncated", "count", "unsafe-path"])
def test_incomplete_or_corrupt_captures_are_rejected_before_read(
    tmp_path: Path, damage: str
) -> None:
    """Neither file existence nor a self-declared completion may bypass full validation."""
    root = tmp_path / "run"
    reference, _ = saved(root)
    folder = capture_folder(root)
    manifest = folder / "manifest.json"
    if damage == "missing-manifest":
        manifest.unlink()
    elif damage == "truncated":
        path = folder / "samples.jsonl"
        path.write_bytes(path.read_bytes()[:-10])
    else:
        document = json.loads(manifest.read_bytes())
        if damage == "count":
            document["sample_count"] += 1
        else:
            document["files"]["../outside.jsonl"] = document["files"].pop("samples.jsonl")
        document.pop("capture_id")
        document["capture_id"] = hashlib.sha256(canonical(document)).hexdigest()
        manifest.write_bytes(canonical(document))
        reference = CaptureRef(document["capture_id"])
    with pytest.raises(SourceError):
        build_capture_replay(root).execute(replay_request(reference, end=60))


@pytest.mark.parametrize("damage", ["bool-numeric", "duplicate", "order", "raw-time", "policy"])
def test_rehashed_semantic_corruption_is_still_rejected(tmp_path: Path, damage: str) -> None:
    """Validate row contracts and exact grids even when an attacker repairs all checksums."""
    root = tmp_path / "run"
    saved(root)
    path = capture_folder(root) / "samples.jsonl"
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    if damage == "bool-numeric":
        rows[0]["value"] = True
    elif damage == "duplicate":
        rows[1] = rows[0]
    elif damage == "order":
        rows[0], rows[1] = rows[1], rows[0]
    elif damage == "raw-time":
        rows[0]["raw_elapsed"] = 99
    else:
        rows[0]["expected_interval_seconds"] = 1
    path.write_bytes(b"".join(canonical(row) for row in rows))
    reseal(root)
    document = json.loads((capture_folder(root) / "manifest.json").read_bytes())
    with pytest.raises(SourceError):
        build_capture_replay(root).execute(
            replay_request(CaptureRef(document["capture_id"]), end=60)
        )


@pytest.mark.ac("PBI-005-04:AC3")
def test_partial_source_and_existing_destination_never_publish_completion(tmp_path: Path) -> None:
    """Refuse incomplete sources and avoid overwriting accepted capture files."""
    root = tmp_path / "run"
    incomplete = replace(generated(), status=SourceStatus.INCOMPLETE)
    with pytest.raises(SourceError):
        build_capture_writer(root).execute(incomplete)
    assert not (capture_folder(root) / "manifest.json").exists()
    saved(root)
    before = (capture_folder(root) / "manifest.json").read_bytes()
    with pytest.raises(SourceError):
        build_capture_writer(root).execute(generated(seed=29))
    assert (capture_folder(root) / "manifest.json").read_bytes() == before


def test_symlink_redirect_is_rejected(tmp_path: Path) -> None:
    """Exercise actual filesystem redirects where the platform permits symlink creation."""
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    try:
        link.symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("this host does not permit unprivileged symlink creation")
    with pytest.raises(SourceError):
        build_capture_writer(link / "run").execute(generated())
    assert list(real.iterdir()) == []


@pytest.mark.ac("PBI-005-04:AC3")
def test_manifest_publication_failure_retains_only_incomplete_diagnostics(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An interruption after data staging must not leave an accepted completion marker."""
    from tssource.infrastructure import capture_files

    original = capture_files.os.replace

    def fail_manifest(source: Path, target: Path) -> None:
        """Fail only the final completion publication, preserving ordinary diagnostic writes."""
        if target.name == "manifest.json":
            raise OSError("simulated completion interruption")
        original(source, target)

    monkeypatch.setattr(capture_files.os, "replace", fail_manifest)
    root = tmp_path / "run"
    with pytest.raises(SourceError):
        build_capture_writer(root).execute(generated())
    folder = capture_folder(root)
    assert not (folder / "manifest.json").exists()
    assert json.loads((folder / "execution.json").read_bytes())["status"] == "failed"
    assert not list(folder.glob("*.tmp"))
    with pytest.raises(SourceError):
        build_capture_replay(root).execute(replay_request(CaptureRef("0" * 64), end=60))


@pytest.mark.ac("PBI-005-04:AC6")
def test_replay_does_not_import_vendor_or_regenerate_values(
    hour: HourCapture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Prove the portable read path while explicitly denying every generator/vendor route."""
    from tssource.application.synthetic_source import GenerateSynthetic

    original = builtins.__import__

    def guard(name: str, *args: object, **kwargs: object) -> object:
        """Reject any vendor-adapter/runtime import even on a workstation where it exists."""
        assert name.split(".")[0] not in {"clr", "pythonnet", "simcentralconnect"}
        assert not name.startswith("tssource.infrastructure.aveva")
        return original(name, *args, **kwargs)

    def forbidden(*args: object, **kwargs: object) -> None:
        """Fail if replay attempts to replace stored observations with fresh synthetic output."""
        raise AssertionError("replay must not regenerate observations")

    monkeypatch.setattr(builtins, "__import__", guard)
    monkeypatch.setattr(GenerateSynthetic, "execute", forbidden)
    root, reference, _ = hour
    assert (
        len(list(build_capture_replay(root).execute(replay_request(reference, end=1)).samples))
        == 10
    )


@pytest.mark.ac("PBI-005-04:AC6")
def test_native_physical_provenance_and_excursions_survive_replay(tmp_path: Path) -> None:
    """Test the physical-origin native contract, without representing a licensed capture proof."""
    from tssource.domain.process_source.inputs import AvevaInputs
    from tssource.domain.process_source.provenance import SourceProvenance

    source = generated(1)
    points = tuple(
        replace(point, id=point.id.replace("synthetic:reference-v1", "aveva:fixture"))
        for point in source.contract.points
    )
    contract = replace(source.contract, source_id="aveva:fixture", points=points)
    request = replace(
        source.request,
        backend=BackendKind.AVEVA,
        point_ids=tuple(point.id for point in points),
        inputs=AvevaInputs("native-fixture", "initial"),
        operation=SourceOperation.CAPTURE,
    )
    provenance = SourceProvenance(
        BackendKind.AVEVA,
        BackendKind.AVEVA,
        BackendKind.AVEVA,
        "native-contract-test",
        "no-vendor-runtime",
        model_id="native-fixture",
        model_hash="a" * 64,
        mapping_hash="b" * 64,
        baseline_id="initial",
        baseline_hash="c" * 64,
    )
    samples = tuple(
        replace(sample, point=point, value=300.5 if index == 0 else sample.value)
        for index, (sample, point) in enumerate(zip(source.samples, points, strict=True))
    )
    physical = SourceResult(contract, request, provenance, source.actual, samples, 10)
    root = tmp_path / "run"
    reference = build_capture_writer(root).execute(physical)
    result = build_capture_replay(root).execute(
        replay_request(reference, end=1, points=tuple(point.id for point in points))
    )
    assert result.provenance.origin_backend is BackendKind.AVEVA and result.provenance.seed is None
    assert result.provenance.model_hash == "a" * 64 and result.provenance.baseline_hash == "c" * 64
    assert (
        next(sample.value for sample in result.samples if sample.point.id.endswith(":flow.pv"))
        == 300.5
    )


def test_file_changed_after_verification_is_rejected_before_iteration(tmp_path: Path) -> None:
    """A lazy result may not silently reopen a different file than the verified version."""
    root = tmp_path / "run"
    reference, _ = saved(root)
    result = build_capture_replay(root).execute(replay_request(reference, end=60))
    sample_file = capture_folder(root) / "samples.jsonl"
    sample_file.write_bytes(sample_file.read_bytes() + b"{}\n")
    with pytest.raises(SourceError, match="limit|changed"):
        next(iter(result.samples))


def test_lazy_file_disappearance_is_a_handled_source_failure(tmp_path: Path) -> None:
    """A file lost after verification must not escape the lazy stream as a raw OS exception."""
    root = tmp_path / "run"
    reference, _ = saved(root)
    result = build_capture_replay(root).execute(replay_request(reference, end=60))
    (capture_folder(root) / "samples.jsonl").unlink()
    with pytest.raises(SourceError):
        next(iter(result.samples))


def test_producer_failure_preserves_unknown_outcome_and_corrective_action(tmp_path: Path) -> None:
    """Retain source intervention context instead of suggesting a blind retry."""
    from collections.abc import Iterator

    from tssource.domain.process_source.observation import CleanSample

    source = generated(1)
    failure = SourceError(
        "injected source advance timeout",
        operation="advance",
        category="timeout",
        known_state="outcome_unknown",
        corrective_action="inspect the owned run before any retry",
    )

    def failing_samples() -> Iterator[CleanSample]:
        """Expose one row, then require intervention without claiming mutation completion."""
        yield next(iter(source.samples))
        raise failure

    root = tmp_path / "run"
    with pytest.raises(SourceError) as caught:
        build_capture_writer(root).execute(replace(source, samples=failing_samples()))
    assert caught.value is failure
    diagnostic = json.loads((capture_folder(root) / "execution.json").read_bytes())
    assert diagnostic["source_failure"]["known_state"] == "outcome_unknown"
    assert diagnostic["source_failure"]["corrective_action"] == failure.corrective_action
    assert not (capture_folder(root) / "manifest.json").exists()


@pytest.mark.parametrize(
    "damage", ["oversize-manifest", "oversize-row", "duplicate-json-key", "nan"]
)
def test_bounded_strict_json_rejects_untrusted_content(tmp_path: Path, damage: str) -> None:
    """Reject oversize, duplicate-key and nonfinite inputs before exposing any accepted data."""
    root = tmp_path / "run"
    reference, _ = saved(root)
    folder = capture_folder(root)
    if damage == "oversize-manifest":
        with (folder / "manifest.json").open("ab") as file:
            file.truncate(2 * 1024 * 1024 + 1)
    else:
        path = folder / "samples.jsonl"
        rows = path.read_bytes().splitlines(keepends=True)
        if damage == "oversize-row":
            row = json.loads(rows[0])
            row["padding"] = "x" * (16 * 1024)
            rows[0] = canonical(row)
        elif damage == "duplicate-json-key":
            rows[0] = rows[0].replace(b"{", b'{"validity":false,', 1)
        else:
            row = json.loads(rows[0])
            row["value"] = "PLACEHOLDER"
            rows[0] = canonical(row).replace(b'"PLACEHOLDER"', b"NaN")
        path.write_bytes(b"".join(rows))
        reseal(root)
        reference = CaptureRef(json.loads((folder / "manifest.json").read_bytes())["capture_id"])
    with pytest.raises(SourceError):
        build_capture_replay(root).execute(replay_request(reference, end=60))


def test_windows_reparse_attribute_is_a_redirect() -> None:
    """Exercise Windows redirect recognition without requiring permission to create a junction."""
    from types import SimpleNamespace

    from tssource.infrastructure.capture_paths import redirected

    assert redirected(SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x400))


@pytest.mark.ac("PBI-005-04:AC3")
def test_staging_io_failure_never_publishes_or_leaves_temporary_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise an actual staging failure before any final data filename is published."""
    from tssource.infrastructure import capture_files

    def fail_sync(descriptor: int) -> None:
        """Simulate failure of durable staging, including unavailable diagnostic writes."""
        raise OSError("simulated staging I/O failure")

    monkeypatch.setattr(capture_files.os, "fsync", fail_sync)
    root = tmp_path / "run"
    with pytest.raises(SourceError):
        build_capture_writer(root).execute(generated(1))
    assert not (capture_folder(root) / "manifest.json").exists()
    assert not list(capture_folder(root).glob("*.tmp"))


@pytest.mark.parametrize("damage", ["missing", "duplicate", "extra", "raw-time"])
def test_invalid_source_grid_is_rejected_during_staging(tmp_path: Path, damage: str) -> None:
    """Validate actual source rows rather than accepting their self-declared sample count."""
    source = generated(1)
    samples = list(source.samples)
    if damage == "missing":
        samples.pop()
    elif damage == "duplicate":
        samples[1] = samples[0]
    elif damage == "extra":
        samples.append(samples[0])
    else:
        samples[0] = replace(samples[0], instant=replace(samples[0].instant, raw_value=99))
    root = tmp_path / "run"
    with pytest.raises(SourceError):
        build_capture_writer(root).execute(replace(source, samples=samples))
    assert not (capture_folder(root) / "manifest.json").exists()


@pytest.mark.parametrize("kind", ["manifest", "labels"])
def test_metadata_budget_is_checked_before_completion(tmp_path: Path, kind: str) -> None:
    """Apply the approved metadata cap to the manifest and separate process-label metadata."""
    from tssource.domain.process_source.inputs import SourceParameter
    from tssource.domain.process_source.observation import ProcessLabel

    source = generated(1)
    if kind == "manifest":
        source = replace(
            source,
            provenance=replace(
                source.provenance,
                versions=(SourceParameter("large-version-field", "x" * (2 * 1024 * 1024)),),
            ),
        )
    else:
        labels = tuple(
            ProcessLabel(
                str(index),
                (IDS[0],),
                "metadata-budget-test",
                source.request.window,
                (SourceParameter("description", "x" * 2048),),
            )
            for index in range(1200)
        )
        source = replace(source, labels=labels)
    root = tmp_path / "run"
    with pytest.raises(SourceError):
        build_capture_writer(root).execute(source)
    assert not (capture_folder(root) / "manifest.json").exists()


def test_replay_cannot_select_a_declared_but_unrecorded_point(tmp_path: Path) -> None:
    """Expose only captured points, even when the original source declares additional channels."""
    source = generated(1)
    selected = (IDS[0], IDS[8], IDS[9])
    source = build_synthetic_source().execute(replace(source.request, point_ids=selected))
    root = tmp_path / "run"
    reference = build_capture_writer(root).execute(source)
    replay = build_capture_replay(root)
    result = replay.execute(replay_request(reference, end=1, points=selected))
    assert {point.id for point in result.contract.points} == set(selected)
    assert len(list(result.samples)) == 3
    with pytest.raises(SourceError, match="unknown"):
        replay.execute(replay_request(reference, end=1, points=(IDS[7],)))


def test_conflicting_provenance_is_rejected_before_creating_a_run(tmp_path: Path) -> None:
    """Seed/profile metadata cannot claim a different original generation experiment."""
    source = generated(1)
    conflicting = replace(source, provenance=replace(source.provenance, seed=29))
    root = tmp_path / "run"
    with pytest.raises(SourceError, match="provenance"):
        build_capture_writer(root).execute(conflicting)
    assert not root.exists()


@pytest.mark.ac("PBI-005-04:AC3")
def test_staged_byte_corruption_is_detected_before_publication(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Recompute on-disk staged hashes instead of trusting only the writer's input buffers."""
    from collections.abc import Iterable

    from tssource.infrastructure import capture_writer
    from tssource.infrastructure.capture_files import StagedFile

    original = capture_writer.stage
    changed = False

    def corrupt(folder: Path, pieces: Iterable[bytes], limit: int) -> StagedFile:
        """Change the first staged byte without updating its observed identity or length."""
        nonlocal changed
        staged = original(folder, pieces, limit)
        if not changed:
            data = staged.path.read_bytes()
            staged.path.write_bytes(b"[" + data[1:])
            changed = True
        return staged

    monkeypatch.setattr(capture_writer, "stage", corrupt)
    root = tmp_path / "run"
    with pytest.raises(SourceError):
        build_capture_writer(root).execute(generated(1))
    assert not (capture_folder(root) / "manifest.json").exists()
