"""Read canonical bounded rows from the exact file versions verified for a capture."""

import hashlib
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from tssource.domain.process_source.capture import MAX_ROW_BYTES
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.observation import CleanSample
from tssource.domain.process_source.point import SourcePoint
from tssource.infrastructure import capture_json as js
from tssource.infrastructure.capture_paths import FileStamp, reading
from tssource.infrastructure.capture_rows import decode_sample


def json_rows(path: Path, digest: str, size: int, stamp: FileStamp) -> Iterator[object]:
    """Decode one bounded canonical row at a time and reconcile every referenced byte."""
    observed, count = hashlib.sha256(), 0
    with reading(path, size, stamp) as file:
        while row := file.readline(MAX_ROW_BYTES + 1):
            count += len(row)
            if len(row) > MAX_ROW_BYTES or count > size:
                raise SourceError("capture JSONL stream exceeds its declared row/file bounds")
            observed.update(row)
            yield js.document(row)
    if count != size or observed.hexdigest() != digest:
        raise SourceError("capture data hash or size does not match its completed manifest")


@dataclass(frozen=True, slots=True)
class StoredSamples(Iterable[CleanSample]):
    """Reopen only the verified version and retain original typed values and metadata."""

    path: Path
    digest: str
    size: int
    stamp: FileStamp
    points: Mapping[str, SourcePoint]

    def __iter__(self) -> Iterator[CleanSample]:
        """Reject wrong types, metadata and order without silently sorting stored corruption."""
        previous: tuple[datetime, str] | None = None
        try:
            for row in json_rows(self.path, self.digest, self.size, self.stamp):
                sample = decode_sample(row, self.points)
                key = (sample.instant.utc, sample.point.id)
                if previous is not None and key <= previous:
                    raise SourceError(
                        "capture sample keys are duplicated or out of canonical order"
                    )
                previous = key
                yield sample
        except (ValueError, TypeError, OverflowError, RecursionError) as error:
            raise SourceError("capture row contains invalid native values") from error
        except OSError as error:
            raise SourceError(
                "verified capture samples could not be read",
                operation="read",
                category="invalid_capture",
                known_state="unaccepted",
                corrective_action="select an intact completed private capture",
            ) from error
