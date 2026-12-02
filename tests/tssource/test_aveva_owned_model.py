"""Clone only the chosen fictional model's identity and reject unsafe XML."""

import pytest

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.owned_model import prepare_owned_model


@pytest.mark.ac("PBI-005-02:AC6")
def test_clone_changes_only_top_level_name(tmp_path):
    """Original bytes and nested equipment identities are preserved."""
    original = b"<Simulation><Name>Example</Name><Model><Name>FC1</Name></Model></Simulation>"
    source = tmp_path / "example.simx"
    source.write_bytes(original)
    target = tmp_path / "owned.simx"
    prepare_owned_model(source, target, "orion-test")
    assert source.read_bytes() == original
    assert target.read_bytes() == original.replace(b"Example", b"orion-test")
    with pytest.raises(FileExistsError):
        prepare_owned_model(source, target, "orion-test")


@pytest.mark.parametrize("raw", [b"<!DOCTYPE a><a/>", b'<!ENTITY x "bad"><a/>'])
def test_unsafe_xml_rejected_before_output(tmp_path, raw):
    """External entities and DTDs cannot reach a parser or simulator."""
    source = tmp_path / "example.simx"
    source.write_bytes(raw)
    with pytest.raises(SourceError):
        prepare_owned_model(source, tmp_path / "owned.simx", "orion-test")


def test_nested_name_before_identity_cannot_be_rewritten(tmp_path):
    """An unfamiliar layout cannot accidentally rename a nested equipment element."""
    source = tmp_path / "example.simx"
    source.write_bytes(b"<Simulation><Model><Name>X</Name></Model><Name>X</Name></Simulation>")
    target = tmp_path / "owned.simx"
    with pytest.raises(SourceError):
        prepare_owned_model(source, target, "orion-test")
    assert not target.exists()
