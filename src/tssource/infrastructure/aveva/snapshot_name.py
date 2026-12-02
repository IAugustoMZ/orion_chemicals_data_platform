"""Name a newly authored baseline durably in its private exported model metadata."""

import re
from pathlib import Path

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.owned_model import read_model_xml


def name_owned_snapshot(source: Path, target: Path, native_name: str) -> None:
    """Change one owned dynamic snapshot Name, preserving all physics and values.

    The installed SDK's rename can affect only the client cache. This authoring remedy
    operates on a private owned export, which must be imported under a fresh owned identity
    and checked again before use. It never changes the original or overwrites an artifact.
    """
    raw, root = read_model_xml(source)
    fields = {child.tag.rsplit("}", 1)[-1]: child for child in root}
    identity = fields.get("Name")
    if identity is None or not (identity.text or "").startswith("orion-"):
        raise SourceError("snapshot naming requires an owned private export")
    if not re.fullmatch(r"Dyn [0-9]+", native_name) or "Snapshots" not in fields:
        raise SourceError("snapshot naming requires a verified native Dynamics snapshot")
    entries = [
        {child.tag.rsplit("}", 1)[-1]: child.text for child in entry}
        for entry in fields["Snapshots"]
    ]
    selected = [entry for entry in entries if entry.get("Name") == native_name]
    if len(selected) != 1 or selected[0].get("Mode") != "Dynamics":
        raise SourceError("snapshot naming target is absent or not uniquely dynamic")
    if any(entry.get("Name") == "orion-initial" for entry in entries):
        raise SourceError("declared baseline name already exists")
    old = f"<Name>{native_name}</Name>".encode("ascii")
    if raw.count(old) != 1:
        raise SourceError("snapshot naming layout is ambiguous")
    with target.open("xb") as stream:
        stream.write(raw.replace(old, b"<Name>orion-initial</Name>", 1))
