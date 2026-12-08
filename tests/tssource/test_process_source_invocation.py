"""Exercise source commands as portable callers and preserve honest physical outcomes."""

import builtins
import json
import subprocess
import sys
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import asdict
from itertools import islice
from pathlib import Path

import pytest
from typer.testing import CliRunner

from tssource.domain.process_source.observation import CleanSample
from tssource.interfaces.cli.app import app

runner = CliRunner()
ORIGIN = "2026-01-01T00:00:00Z"


def capture(output: Path, seconds: int = 60) -> dict[str, object]:
    """Invoke a fresh seeded capture and decode only its public summary."""
    result = runner.invoke(
        app,
        [
            "source",
            "capture",
            "--origin",
            ORIGIN,
            "--seconds",
            str(seconds),
            "--seed",
            "17",
            "--out",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output
    return json.loads(result.output)


def canonical_samples(samples: Iterable[CleanSample]) -> Iterator[CleanSample]:
    """Sort each ten-channel instant to compare the generator with canonical file ordering."""
    stream = iter(samples)
    while batch := tuple(islice(stream, 10)):
        yield from sorted(batch, key=lambda sample: sample.point.id)


@pytest.mark.ac("PBI-005-06:AC1")
@pytest.mark.ac("PBI-005-06:AC3")
@pytest.mark.ac("PBI-005-06:AC6")
def test_default_capture_and_short_replay_report_identity_without_values(tmp_path: Path) -> None:
    """Default generation and explicit short replay preserve identity without label leakage."""
    output = tmp_path / "run"
    summary = capture(output)
    assert summary["requested_backend"] == summary["effective_backend"] == "synthetic"
    assert summary["seed"] == 17
    assert summary["sample_count"] == 600
    assert "samples" not in summary and "labels" not in summary
    result = runner.invoke(
        app, ["source", "replay", "--capture", str(output), "--seconds", "21600"]
    )
    assert result.exit_code == 0, result.output
    replayed = json.loads(result.output)
    assert replayed["status"] == "end_of_history"
    assert replayed["effective_backend"] == "replay"
    assert replayed["origin_backend"] == "synthetic"
    assert replayed["capture_id"] == summary["capture_id"]
    assert replayed["sample_count"] == 600


@pytest.mark.ac("PBI-005-06:AC2")
@pytest.mark.parametrize("extra", [[], ["--prepared", "missing", "--sdk-root", "missing"]])
def test_missing_physical_inputs_are_usage_errors(extra: list[str]) -> None:
    """A physical command cannot start until every explicit trusted input is supplied."""
    result = runner.invoke(
        app, ["source", "capture", "--backend", "aveva", "--origin", ORIGIN, *extra]
    )
    assert result.exit_code == 2
    assert "Traceback" not in result.output


@pytest.mark.ac("PBI-005-06:AC2")
def test_unusable_physical_assets_fail_without_substitution(tmp_path: Path) -> None:
    """Explicit physical failure produces no synthetic capture or success summary."""
    output = tmp_path / "out"
    result = runner.invoke(
        app,
        [
            "source",
            "capture",
            "--backend",
            "aveva",
            "--origin",
            ORIGIN,
            "--prepared",
            str(tmp_path / "missing"),
            "--sdk-root",
            str(tmp_path / "sdk"),
            "--installation",
            str(tmp_path / "aps"),
            "--out",
            str(output),
        ],
    )
    assert result.exit_code == 1, result.output
    assert "Traceback" not in result.output
    assert not output.exists()


@pytest.mark.ac("PBI-005-06:AC1")
@pytest.mark.parametrize(
    "arguments",
    [
        ["source", "--help"],
        ["source", "capture", "--help"],
        ["source", "replay", "--help"],
        ["source", "probe", "--help"],
    ],
)
def test_source_help_is_available(arguments: list[str]) -> None:
    """Every source command is discoverable before any resources are supplied."""
    assert runner.invoke(app, arguments).exit_code == 0


@pytest.mark.ac("PBI-005-06:AC2")
@pytest.mark.parametrize(
    "extra",
    [
        ["--installation", "aps"],
        ["--prepared", "proof"],
        ["--step-seconds", "2"],
        ["--seconds", "0"],
        ["--seconds", "200001"],
        ["--origin", "not-a-time"],
        ["--origin", "2026-01-01T00:00:00+01:00"],
        ["--origin", "9999-12-31T23:59:59Z"],
        ["--backend", "replay"],
    ],
)
def test_invalid_portable_options_create_no_output(tmp_path: Path, extra: list[str]) -> None:
    """Invalid combinations and unsupported grids fail as usage before output publication."""
    output = tmp_path / "out"
    result = runner.invoke(
        app, ["source", "capture", "--origin", ORIGIN, "--out", str(output), *extra]
    )
    assert result.exit_code == 2, result.output
    assert not output.exists()


@pytest.mark.ac("PBI-005-06:AC4")
def test_portable_replay_does_not_claim_new_physical_acceptance(tmp_path: Path) -> None:
    """A completed portable operation explicitly leaves licensed physical acceptance unrun."""
    summary = capture(tmp_path / "run")
    assert summary["acceptance"] == {"portable": "passed", "licensed_physical": "not_run"}
    result = runner.invoke(app, ["source", "replay", "--capture", str(tmp_path / "run")])
    assert json.loads(result.output)["acceptance"] == summary["acceptance"]


@pytest.mark.ac("PBI-005-06:AC2")
@pytest.mark.parametrize(
    "message", ["installation unavailable", "runtime fingerprint mismatch", "owned pilot failed"]
)
def test_explicit_physical_root_is_forwarded_and_failure_stays_failed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    message: str,
) -> None:
    """Exercise CLI wiring with a rejecting physical boundary; this is not licensed proof."""
    from datetime import datetime

    from tssource import bootstrap
    from tssource.domain.process_source.errors import SourceError

    seen: list[Path] = []

    def fail(
        sdk: Path, installation: Path, prepared: Path, output: Path, origin: datetime
    ) -> dict[str, object]:
        """Record only the explicitly supplied physical roots and reject execution."""
        seen.extend((sdk, installation, prepared, output))
        raise SourceError(message, category="unavailable")

    monkeypatch.setattr(bootstrap, "run_aveva_capture", fail)
    result = runner.invoke(
        app,
        [
            "source",
            "capture",
            "--backend",
            "aveva",
            "--origin",
            ORIGIN,
            "--sdk-root",
            str(tmp_path / "sdk"),
            "--installation",
            str(tmp_path / "aps"),
            "--prepared",
            str(tmp_path / "proof"),
            "--out",
            str(tmp_path / "out"),
        ],
    )
    assert result.exit_code == 1
    assert message in result.output and "Traceback" not in result.output
    assert seen == [tmp_path / name for name in ("sdk", "aps", "proof", "out")]
    assert not (tmp_path / "out").exists()


@pytest.mark.ac("PBI-005-06:AC2")
def test_corrupt_capture_is_handled_and_preserved(tmp_path: Path) -> None:
    """The invocation boundary reports corruption without rewriting accepted source bytes."""
    root = tmp_path / "run"
    capture(root)
    samples = root / "truth/process-capture/samples.jsonl"
    samples.write_bytes(b"corrupt\n")
    result = runner.invoke(app, ["source", "replay", "--capture", str(root)])
    assert result.exit_code == 1
    assert samples.read_bytes() == b"corrupt\n"
    assert "Traceback" not in result.output


@pytest.mark.ac("PBI-005-06:AC2")
def test_missing_prepared_metadata_field_is_a_handled_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A required proof-field lookup failure cannot escape as a CLI traceback or success."""
    from tssource import bootstrap

    def missing_field(*args: object) -> dict[str, object]:
        """Represent a prepared proof missing runtime identity at the physical boundary."""
        raise KeyError("runtime")

    monkeypatch.setattr(bootstrap, "run_source_physical_capture", missing_field)
    result = runner.invoke(
        app,
        [
            "source",
            "capture",
            "--backend",
            "aveva",
            "--origin",
            ORIGIN,
            "--sdk-root",
            str(tmp_path / "sdk"),
            "--installation",
            str(tmp_path / "aps"),
            "--prepared",
            str(tmp_path / "proof"),
        ],
    )
    assert result.exit_code == 1
    assert "missing a required field" in result.output
    assert "Traceback" not in result.output


@pytest.mark.ac("PBI-005-06:AC3")
def test_omitted_output_and_seed_use_environment_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A caller can use configured defaults repeatedly without overwriting prior captures."""
    monkeypatch.setenv("TSSOURCE_OUT", str(tmp_path))
    monkeypatch.setenv("TSSOURCE_SEED", "29")
    args = ["source", "capture", "--origin", ORIGIN, "--seconds", "1"]
    first = runner.invoke(app, args)
    second = runner.invoke(app, args)
    assert first.exit_code == second.exit_code == 0
    left, right = json.loads(first.output), json.loads(second.output)
    assert left["seed"] == right["seed"] == 29
    assert left["capture_path"] != right["capture_path"]
    assert left["capture_id"] == right["capture_id"]


@pytest.mark.ac("PBI-005-06:AC3")
def test_replay_selection_and_start_preserve_original_history(tmp_path: Path) -> None:
    """CLI filters preserve point identity and expose only the requested recorded slice."""
    root = tmp_path / "run"
    capture(root)
    point = "synthetic:reference-v1:flow.pv"
    args = [
        "source",
        "replay",
        "--capture",
        str(root),
        "--point",
        point,
        "--start",
        "2026-01-01T00:00:30Z",
        "--seconds",
        "10",
    ]
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.output
    summary = json.loads(result.output)
    assert summary["point_count"] == 1 and summary["sample_count"] == 10
    assert summary["actual_history"] == summary["requested_history"]
    assert summary["actual_history"]["start"] == "2026-01-01T00:00:30+00:00"
    assert runner.invoke(app, [*args, "--point", point]).exit_code == 2
    assert runner.invoke(app, [*args, "--point", "unknown"]).exit_code == 2


@pytest.mark.ac("PBI-005-06:AC1")
def test_fresh_import_and_help_do_not_attempt_vendor_import() -> None:
    """Guard a fresh Python interpreter so module cache cannot hide vendor startup imports."""
    code = """
import builtins
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name.split('.')[0] in ('clr', 'pythonnet', 'simcentralconnect', 'System'):
        raise AssertionError('vendor import attempted: ' + name)
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
from tssource.interfaces.cli.app import app
from typer.testing import CliRunner
assert CliRunner().invoke(app, ['source', '--help']).exit_code == 0
import pytest
assert pytest.main(['tests/tssource', '--collect-only', '--no-cov', '-q']) == 0
"""
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.ac("PBI-005-06:AC1")
@pytest.mark.ac("PBI-005-06:AC5")
@pytest.mark.ac("PBI-005-06:AC6")
def test_full_day_capture_replay_reconciles_values_labels_and_policies(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Compare all day-long original values and labels to archive/replay without vendor access."""
    from tssource.bootstrap import build_synthetic_source
    from tssource.infrastructure.capture_reader import read_manifest
    from tssource.infrastructure.capture_rows import decode_label

    original_import = builtins.__import__

    def guarded(name: str, *args: object, **kwargs: object) -> object:
        """Fail any proprietary import during the complete portable data path."""
        if name.split(".")[0] in ("clr", "pythonnet", "simcentralconnect", "System"):
            raise AssertionError("portable invocation attempted vendor import")
        if name.startswith("tssource.infrastructure.aveva"):
            raise AssertionError("portable invocation attempted physical host adapter import")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    root = tmp_path / "day"
    summary = capture(root, 86400)
    assert summary["sample_count"] == 864000
    metadata, reference, _ = read_manifest(root)
    original = build_synthetic_source().execute(metadata.request)
    folder = root / "truth/process-capture"
    labels = tuple(
        decode_label(json.loads(row))
        for row in (folder / "process-labels.jsonl").read_text().splitlines()
    )
    assert labels == original.labels
    assert metadata.label_count == len(labels)
    assert {p.id: p for p in metadata.contract.points} == {
        p.id: p for p in original.contract.points
    }
    assert metadata.contract.time_basis == original.contract.time_basis
    assert metadata.contract.limits == original.contract.limits
    assert asdict(metadata.provenance) == asdict(original.provenance)
    count = 0
    with (folder / "samples.jsonl").open(encoding="utf-8") as stream:
        for expected, line in zip(canonical_samples(original.samples), stream, strict=True):
            row: Mapping[str, object] = json.loads(line)
            assert row == {
                "point_id": expected.point.id,
                "utc": expected.instant.utc.isoformat(timespec="microseconds").replace(
                    "+00:00", "Z"
                ),
                "raw_elapsed": expected.instant.raw_value,
                "raw_unit": expected.instant.raw_unit.value,
                "value": expected.value,
                "unit": expected.point.unit,
                "data_type": expected.point.data_type.value,
                "scan_class": expected.point.scan_class.value,
                "expected_interval_seconds": expected.point.expected_interval_seconds,
                "validity": expected.valid,
            }
            count += 1
    assert count == 864000
    assert reference.capture_id == summary["capture_id"]
    result = runner.invoke(
        app, ["source", "replay", "--capture", str(root / "truth/process-capture")]
    )
    assert result.exit_code == 0, result.output
    replayed = json.loads(result.output)
    assert replayed["sample_count"] == count
    assert replayed["capture_id"] == summary["capture_id"]
    assert replayed["actual_history"] == summary["actual_history"]
