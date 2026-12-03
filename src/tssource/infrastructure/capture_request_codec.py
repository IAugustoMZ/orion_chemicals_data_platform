"""Preserve logical source requests while normalizing selection order for capture identity."""

from dataclasses import asdict, fields

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import AvevaInputs, SyntheticInputs
from tssource.domain.process_source.model import BackendKind, SourceOperation
from tssource.domain.process_source.request import SourceRequest
from tssource.infrastructure import capture_json as js


def encode_request(request: SourceRequest) -> dict[str, object]:
    """Exclude incidental point-read order without dropping any logical experiment bound."""
    result: dict[str, object] = asdict(request)
    result["point_ids"] = sorted(request.point_ids)
    return result


def decode_request(value: object) -> SourceRequest:
    """Restore only original generation inputs; replay is not a new generation backend."""
    row = js.record(value, tuple(field.name for field in fields(SourceRequest)))
    backend = BackendKind(js.text(row["backend"]))
    inputs: SyntheticInputs | AvevaInputs
    if backend is BackendKind.SYNTHETIC:
        raw = js.record(row["inputs"], ("seed", "profile_id", "parameters"))
        inputs = SyntheticInputs(
            js.integer(raw["seed"]), js.text(raw["profile_id"]), js.parameters(raw["parameters"])
        )
    elif backend is BackendKind.AVEVA:
        raw = js.record(row["inputs"], ("model_id", "baseline_id", "parameters"))
        inputs = AvevaInputs(
            js.text(raw["model_id"]), js.text(raw["baseline_id"]), js.parameters(raw["parameters"])
        )
    else:
        raise SourceError("capture manifest must identify original generation inputs")
    points = tuple(js.text(item) for item in js.array(row["point_ids"]))
    if points != tuple(sorted(points)):
        raise SourceError("capture request points are not in canonical order")
    return SourceRequest(
        backend,
        js.instant(row["origin"]),
        js.instant(row["experiment_end"]),
        js.window(row["window"]),
        js.integer(row["grid_us"]),
        points,
        inputs,
        SourceOperation(js.text(row["operation"])),
    )
