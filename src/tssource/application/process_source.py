"""Small source/storage ports keep vendor and file types outside application contracts."""

from typing import Protocol

from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.result import CaptureRef, SourceContinuation, SourceResult


class ProcessSource(Protocol):
    """Execute only supported, already validated source work using native state."""

    def execute(
        self, request: SourceRequest, continuation: SourceContinuation | None = None
    ) -> SourceResult:
        """Return actual coverage and separate labels, or raise a handled source error."""
        ...


class CaptureStore(Protocol):
    """Commit/read verified private captures without exposing storage implementation types."""

    def commit(self, result: SourceResult) -> CaptureRef:
        """Consume and verify declared data before publishing a completed content reference."""
        ...

    def read(self, reference: CaptureRef) -> tuple[SourceContract, SourceResult]:
        """Validate an accepted capture and return its native contract and logical values."""
        ...
