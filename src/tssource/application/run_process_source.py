"""Invoke a selected source and summarize native results without exposing private rows."""

from dataclasses import asdict

from tssource.application.capture import WriteCapture
from tssource.application.source_selection import SelectProcessSource
from tssource.domain.process_source.capabilities import SourceCapabilities, validate_request
from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.model import BackendKind, SourceStatus
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.result import SourceResult


class InvocationUsageError(SourceError):
    """Identify invalid caller options before an adapter performs work."""


class RunProcessSource:
    """Coordinate validated lazy source selection and optional completed publication."""

    def __init__(self, selector: SelectProcessSource) -> None:
        """Receive factories through the existing source selector."""
        self._selector = selector

    def execute(
        self,
        request: SourceRequest,
        contract: SourceContract,
        capabilities: SourceCapabilities,
        writer: WriteCapture | None = None,
    ) -> dict[str, object]:
        """Consume values before reporting success; preserve all adapter failures."""
        try:
            validate_request(request, contract, capabilities)
        except SourceError as error:
            raise InvocationUsageError(str(error)) from error
        result = self._selector.execute(request, contract, capabilities)
        if result.status is SourceStatus.INCOMPLETE:
            raise SourceError("source returned incomplete history", category="incomplete")
        reference = writer.execute(result) if writer is not None else None
        if writer is None and sum(1 for _ in result.samples) != result.sample_count:
            raise SourceError("consumed sample count differs from declared result")
        document = summarize_source(result)
        if reference is not None:
            document["capture_id"] = reference.capture_id
        return document


def summarize_source(result: SourceResult) -> dict[str, object]:
    """Project metadata only; samples and private labels cannot enter the summary."""
    provenance = asdict(result.provenance)
    return {
        **provenance,
        "operation": result.request.operation.value,
        "status": result.status.value,
        "point_count": len(result.request.point_ids),
        "sample_count": result.sample_count,
        "label_count": len(result.labels),
        "acceptance": {
            "portable": "passed" if result.request.backend is not BackendKind.AVEVA else "not_run",
            "licensed_physical": "not_run",
        },
        "requested_history": {
            "start": result.request.window.start.isoformat(),
            "end": result.request.window.end.isoformat(),
        },
        "actual_history": None
        if result.actual is None
        else {
            "start": result.actual.start.isoformat(),
            "end": result.actual.end.isoformat(),
        },
    }
