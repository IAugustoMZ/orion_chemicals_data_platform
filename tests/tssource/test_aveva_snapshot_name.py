"""Make the declared baseline name durable when the SDK only renames its client cache."""

import pytest

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.snapshot_name import name_owned_snapshot


def test_only_owned_snapshot_name_changes(tmp_path):
    """The local exported copy keeps every process value and original input byte intact."""
    raw = (
        b"<Simulation><Name>orion-test</Name><Snapshots><Snapshot>"
        b"<Name>Dyn 1</Name><Mode>Dynamics</Mode><Data>t,0;FC1.PV,3.75</Data>"
        b"</Snapshot></Snapshots></Simulation>"
    )
    source = tmp_path / "export.simx"
    source.write_bytes(raw)
    target = tmp_path / "named.simx"
    name_owned_snapshot(source, target, "Dyn 1")
    assert source.read_bytes() == raw
    assert target.read_bytes() == raw.replace(b"Dyn 1", b"orion-initial")


def test_nonowned_export_is_refused(tmp_path):
    """A local metadata remedy must never target the shipped example or another model."""
    source = tmp_path / "original.simx"
    source.write_bytes(b"<Simulation><Name>Example</Name></Simulation>")
    with pytest.raises(SourceError):
        name_owned_snapshot(source, tmp_path / "named.simx", "Dyn 1")
