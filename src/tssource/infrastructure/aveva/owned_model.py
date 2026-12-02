"""Prepare a byte-preserving owned copy of a bounded fictional simulation XML file."""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET  # nosec B405
from pathlib import Path

from tssource.domain.process_source.errors import SourceError

_MAX_MODEL_BYTES = 20 * 1024 * 1024


def prepare_owned_model(source: Path, target: Path, owned_name: str) -> str:
    """Change only the top-level Name text, exclusively creating a private copy.

    Return the original SHA-256. Reject DTDs/entities before XML parsing, unknown identity
    layout, UTF-16/32, symlink inputs, oversized models and non-owned output identities.
    The caller must collision-check the new name against the simulator before importing.
    """
    if not re.fullmatch(r"orion-[a-zA-Z0-9-]{1,80}", owned_name):
        raise SourceError("invalid owned model identity")
    raw, root = read_model_xml(source)
    names = [child for child in root if child.tag.rsplit("}", 1)[-1] == "Name"]
    match = re.search(rb"<Name>([^<]*)</Name>", raw)
    if len(names) != 1 or match is None or names[0].text is None:
        raise SourceError("unrecognized top-level model identity layout")
    if match.group(1).decode("utf-8") != names[0].text:
        raise SourceError("ambiguous model identity; inspect XML before import")
    cloned = raw[: match.start(1)] + owned_name.encode("ascii") + raw[match.end(1) :]
    verified = ET.fromstring(cloned)  # noqa: S314  # nosec B314
    identity = [child.text for child in verified if child.tag.rsplit("}", 1)[-1] == "Name"]
    if identity != [owned_name]:
        raise SourceError("model identity is not the first Name element; inspect XML")
    with target.open("xb") as stream:
        stream.write(cloned)
    return hashlib.sha256(raw).hexdigest()


def read_model_xml(source: Path) -> tuple[bytes, ET.Element]:
    """Reject unsafe declarations and oversized inputs before parsing the chosen XML."""
    try:
        if source.is_symlink() or source.stat().st_size > _MAX_MODEL_BYTES:
            raise SourceError("unsafe or oversized model input")
        with source.open("rb") as stream:
            raw = stream.read(_MAX_MODEL_BYTES + 1)
    except OSError as error:
        raise SourceError(
            "cannot read the selected fictional model", operation="prepare"
        ) from error
    if len(raw) > _MAX_MODEL_BYTES or b"\x00" in raw:
        raise SourceError("model must be bounded UTF-8 XML")
    if re.search(rb"<!\s*(DOCTYPE|ENTITY)", raw, re.IGNORECASE):
        raise SourceError("DTD and entities are forbidden in model XML")
    try:
        # The bounded UTF-8 input has no DTD or entity declarations at this point.
        root = ET.fromstring(raw)  # noqa: S314  # nosec B314
    except ET.ParseError as error:
        raise SourceError("invalid model XML") from error
    return raw, root
