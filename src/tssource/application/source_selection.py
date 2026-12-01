"""Validate before constructing exactly one explicitly selected source adapter."""

from collections.abc import Callable, Mapping

from tssource.application.process_source import ProcessSource
from tssource.domain.process_source.capabilities import SourceCapabilities, validate_request
from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.model import BackendKind, ContinuationKind
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.result import SourceContinuation, SourceResult


def resolve_backend(value: str | BackendKind | None) -> BackendKind:
    """Default only to synthetic; resolving identity never imports or probes a vendor host."""
    if value is None:
        return BackendKind.SYNTHETIC
    try:
        return BackendKind(value)
    except ValueError as error:
        raise SourceError("unknown source backend") from error


class SelectProcessSource:
    """Use bootstrap-supplied lazy factories without automatic probing or fallback."""

    def __init__(self, factories: Mapping[BackendKind, Callable[[], ProcessSource]]) -> None:
        """Copy wiring so callers cannot change the registry during an operation."""
        self._factories = dict(factories)

    def execute(
        self,
        request: SourceRequest,
        contract: SourceContract,
        capabilities: SourceCapabilities,
        continuation: SourceContinuation | None = None,
    ) -> SourceResult:
        """Reject unsupported work before factory invocation and preserve adapter failures."""
        validate_request(request, contract, capabilities)
        if continuation is not None and (
            capabilities.continuation is ContinuationKind.NONE
            or continuation.backend is not request.backend
            or continuation.kind is not capabilities.continuation
        ):
            raise SourceError("source does not support the supplied continuation")
        factory = self._factories.get(request.backend)
        if factory is None:
            raise SourceError(
                "selected backend is unavailable",
                category="unavailable",
                corrective_action="configure that backend or start a new explicit request",
            )
        result = factory().execute(request, continuation)
        if result.request != request or result.contract != contract:
            raise SourceError(
                "adapter returned a different request or source contract",
                operation="execute",
                known_state="invalid_result",
            )
        return result
