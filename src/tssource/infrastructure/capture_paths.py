"""Keep private capture access fixed, fresh and free of symlink/reparse redirects."""

import os
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO, TypeAlias

from tssource.domain.process_source.errors import SourceError

FileStamp: TypeAlias = tuple[int, int, int, int, int, int]


def _stamp(info: os.stat_result) -> FileStamp:
    """Identify a file version so a verified stream cannot silently reopen another file."""
    return (
        info.st_dev,
        info.st_ino,
        info.st_mode,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def redirected(info: os.stat_result) -> bool:
    """Recognize POSIX symlinks and Windows reparse redirects without following either."""
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def checked(path: Path, *, directory: bool) -> Path:
    """Reject traversal/redirects in every existing component before any file operation."""
    if ".." in path.parts:
        raise SourceError("capture paths cannot contain parent traversal")
    absolute = path.absolute()
    for part in (*reversed(absolute.parents), absolute):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if redirected(info):
            raise SourceError("capture paths refuse symlink or reparse redirects")
        expect_directory = part != absolute or directory
        valid = stat.S_ISDIR(info.st_mode) if expect_directory else stat.S_ISREG(info.st_mode)
        if not valid:
            raise SourceError("capture path component is not a regular file or directory")
    return absolute


def file_stamp(path: Path, limit: int) -> FileStamp:
    """Require a bounded regular file before opening it, including on untrusted read paths."""
    target = checked(path, directory=False)
    info = target.lstat()
    if info.st_size > limit:
        raise SourceError("capture file exceeds its approved byte limit")
    return _stamp(info)


@contextmanager
def reading(path: Path, limit: int, expected: FileStamp | None = None) -> Iterator[BinaryIO]:
    """Open only the checked regular version and reject changes during bounded consumption."""
    before = file_stamp(path, limit)
    if expected is not None and before != expected:
        raise SourceError("capture file changed after integrity verification")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as file:
        if _stamp(os.fstat(file.fileno())) != before:
            raise SourceError("capture file changed while being opened")
        yield file
        if _stamp(os.fstat(file.fileno())) != before or file_stamp(path, limit) != before:
            raise SourceError("capture file changed during verification or replay")


def prepare(root: Path) -> Path:
    """Create a fresh run and its private directories; never chmod or overwrite existing runs."""
    root = checked(root, directory=True)
    if root.exists():
        raise SourceError("capture publication requires a fresh run destination")
    missing = [part for part in reversed(root.parents) if not part.exists()]
    for part in (*missing, root, root / "truth", root / "truth" / "process-capture"):
        checked(part, directory=True)
        part.mkdir(mode=0o700)
        if os.name != "nt":
            part.chmod(0o700)
    return root / "truth" / "process-capture"
