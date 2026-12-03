"""Implement the small CaptureStore port over one explicitly selected private run directory."""

from pathlib import Path

from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.result import CaptureRef, SourceResult
from tssource.infrastructure.capture_reader import read_capture
from tssource.infrastructure.capture_writer import commit_capture


class PrivateCaptureStore:
    """Keep filesystem paths inside infrastructure while operations exchange native values."""

    def __init__(self, root: Path) -> None:
        """Select one run without reading, creating, resolving or probing any external asset."""
        self._root = root if root.is_absolute() else Path.cwd() / root

    def commit(self, result: SourceResult) -> CaptureRef:
        """Commit complete canonical data in a fresh run; publish a verified manifest last."""
        return commit_capture(self._root, result)

    def read(self, reference: CaptureRef) -> tuple[SourceContract, SourceResult]:
        """Return fully verified original data without writing or loading vendor dependencies."""
        try:
            result = read_capture(self._root, reference)
            return result.contract, result
        except OSError as error:
            raise SourceError(
                "capture files could not be read",
                operation="read",
                category="invalid_capture",
                known_state="unaccepted",
                corrective_action="select a complete intact private capture",
            ) from error
