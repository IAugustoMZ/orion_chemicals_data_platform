"""Parse bounded source operations and report safe summaries with existing CLI exit codes."""

import json
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Annotated

import typer

from tssource import bootstrap
from tssource.application.run_process_source import InvocationUsageError
from tssource.application.source_selection import resolve_backend
from tssource.domain.errors import TssourceError
from tssource.domain.process_source.model import BackendKind
from tssource.domain.process_source.validation import utc

app = typer.Typer(help="Capture or replay explicit process sources.", no_args_is_help=True)
Origin = Annotated[str, typer.Option(help="UTC origin with explicit Z or +00:00 offset.")]
PositiveSeconds = Annotated[int | None, typer.Option(min=1, max=604800)]


def _instant(value: str) -> datetime:
    """Require an explicit UTC instant before a source factory can run."""
    try:
        instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
        utc(instant, "origin/start")
        return instant
    except (ValueError, TssourceError) as error:
        raise typer.BadParameter("origin/start must be an explicit UTC instant") from error


def _report(operation: Callable[[], dict[str, object]]) -> None:
    """Print success JSON only after completion; expose handled failures without traceback."""
    try:
        document = operation()
    except InvocationUsageError as error:
        raise typer.BadParameter(str(error)) from error
    except KeyError as error:
        typer.echo(
            "error: source metadata is missing a required field; inspect selected inputs "
            "and retained owned-run state before retry",
            err=True,
        )
        raise typer.Exit(1) from error
    except (TssourceError, OSError) as error:
        typer.echo(
            f"error: {error}; start a new explicit synthetic/replay request if needed", err=True
        )
        raise typer.Exit(1) from error
    typer.echo(json.dumps(document, sort_keys=True, allow_nan=False))


@app.command("capture")
def capture(
    origin: Origin,
    backend: BackendKind = BackendKind.SYNTHETIC,
    seconds: PositiveSeconds = None,
    step_seconds: Annotated[int, typer.Option(min=1)] = 1,
    seed: Annotated[int | None, typer.Option(min=0)] = None,
    profile: str | None = None,
    prepared: Path | None = None,
    sdk_root: Path | None = None,
    installation: Path | None = None,
    out: Path | None = None,
) -> None:
    """Capture a reference experiment or the explicit reviewed pair of physical pilots."""
    backend = resolve_backend(backend)
    instant = _instant(origin)
    if step_seconds != 1:
        raise typer.BadParameter("source capture requires --step-seconds 1")
    if backend is BackendKind.SYNTHETIC:
        if any(value is not None for value in (prepared, sdk_root, installation)):
            raise typer.BadParameter("synthetic capture rejects physical-only arguments")
        if profile not in (None, "reference-v1"):
            raise typer.BadParameter("only reference-v1 is supported")
        duration = 86400 if seconds is None else seconds
        _calendar_bound(instant, duration)
        _report(lambda: bootstrap.run_source_capture(instant, duration, seed, profile, out))
    elif backend is BackendKind.AVEVA:
        _physical_capture(instant, seconds, seed, profile, prepared, sdk_root, installation, out)
    else:
        raise typer.BadParameter("use source replay --capture DIR for replay")


def _physical_capture(
    origin: datetime,
    seconds: int | None,
    seed: int | None,
    profile: str | None,
    prepared: Path | None,
    sdk_root: Path | None,
    installation: Path | None,
    out: Path | None,
) -> None:
    """Validate all physical-only combinations before constructing the selected operation."""
    if prepared is None or sdk_root is None or installation is None:
        raise typer.BadParameter("AVEVA requires --prepared, --sdk-root and --installation")
    if seed is not None or profile is not None or seconds not in (None, 3600):
        raise typer.BadParameter("AVEVA requires 3600 seconds and rejects seed/profile")
    _calendar_bound(origin, 3600)
    _report(
        lambda: bootstrap.run_source_physical_capture(
            sdk_root, installation, prepared, out, origin
        )
    )


@app.command("replay")
def replay(
    capture: Annotated[
        Path, typer.Option(help="Run root or its truth/process-capture directory.")
    ],
    start: str | None = None,
    seconds: PositiveSeconds = None,
    point: Annotated[list[str] | None, typer.Option(help="Repeat to select point IDs.")] = None,
) -> None:
    """Return actual recorded history with honest end-of-history and no source writes."""
    beginning = None if start is None else _instant(start)
    if beginning is not None and seconds is not None:
        _calendar_bound(beginning, seconds)
    _report(lambda: bootstrap.run_source_replay(capture, beginning, seconds, tuple(point or ())))


@app.command("probe")
def probe(
    backend: Annotated[BackendKind, typer.Option()],
    model: Annotated[Path, typer.Option()],
    sdk_root: Annotated[Path, typer.Option()],
    out: Annotated[Path, typer.Option()],
) -> None:
    """Explicitly prepare one owned fictional model through the existing bounded probe."""
    if backend is not BackendKind.AVEVA:
        raise typer.BadParameter("source probe requires --backend aveva")
    _report(lambda: bootstrap.run_source_probe(sdk_root, model, out))


def _calendar_bound(origin: datetime, seconds: int) -> None:
    """Reject calendar overflow before an output directory or vendor resource is touched."""
    try:
        origin + timedelta(seconds=seconds)
    except OverflowError as error:
        raise typer.BadParameter("requested interval exceeds the supported calendar") from error
