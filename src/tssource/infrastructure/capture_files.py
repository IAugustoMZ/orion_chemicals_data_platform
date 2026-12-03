"""Stage bounded private bytes and atomically replace individual fixed capture files."""

import hashlib
import os
from collections.abc import Iterable
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.capture_paths import checked, reading


@dataclass(frozen=True, slots=True)
class StagedFile:
    """Retain the private staging name and observed content identity until publication."""

    path: Path
    digest: str
    size: int


def discard(path: Path) -> None:
    """Best-effort cleanup removes only a checked owned temporary name, never a redirect."""
    with suppress(OSError, SourceError):
        checked(path, directory=False)
        path.unlink(missing_ok=True)


def stage(folder: Path, pieces: Iterable[bytes], limit: int) -> StagedFile:
    """Stream and fsync private bytes, enforcing the cap even if a producer lies about size."""
    checked(folder, directory=True)
    target = folder / f".capture-{uuid4().hex}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    digest, count = hashlib.sha256(), 0
    try:
        with os.fdopen(os.open(target, flags, 0o600), "wb") as file:
            for piece in pieces:
                count += len(piece)
                if count > limit:
                    raise SourceError("capture stream exceeds its approved byte limit")
                file.write(piece)
                digest.update(piece)
            file.flush()
            os.fsync(file.fileno())
        if os.name != "nt":
            target.chmod(0o600)
        return StagedFile(target, digest.hexdigest(), count)
    except BaseException:
        discard(target)
        raise


def publish(staged: StagedFile, target: Path, *, replace_diagnostic: bool = False) -> None:
    """Publish one owned checked file; only the noncanonical execution diagnostic may change."""
    checked(staged.path, directory=False)
    checked(target, directory=False)
    if target.exists() and not replace_diagnostic:
        raise SourceError("capture publication refuses to overwrite an existing file")
    os.replace(staged.path, target)


def verify(staged: StagedFile) -> None:
    """Recompute staged-byte identity before publication rather than trusting input buffers."""
    digest, count = hashlib.sha256(), 0
    with reading(staged.path, staged.size) as file:
        while piece := file.read(64 * 1024):
            digest.update(piece)
            count += len(piece)
    if count != staged.size or digest.hexdigest() != staged.digest:
        raise SourceError("staged capture file failed byte integrity verification")
