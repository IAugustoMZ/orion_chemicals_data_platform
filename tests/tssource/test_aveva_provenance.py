"""Preserve actual version inputs and reject changes to read-only proof assets."""

import importlib.metadata
import json
import time
from pathlib import Path

import pytest

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.fingerprints import adapter_code_digest
from tssource.infrastructure.aveva.model_access import OwnedModelAccess
from tssource.infrastructure.aveva.probe_artifacts import file_digest, verify_read_only_assets
from tssource.infrastructure.aveva.runtime_identity import runtime_identity


@pytest.mark.ac("PBI-005-02:AC1")
def test_version_mapper_retains_actual_recorded_runtime_fields(tmp_path, monkeypatch):
    """Test the mapper with observed version inputs; the separate live run proves connection."""
    path = Path(__file__).parent / "fixtures/aveva_observed_runtime.json"
    observed = json.loads(path.read_text(encoding="utf-8"))
    sdk = tmp_path / "sdk"
    (sdk / "simcentralconnect").mkdir(parents=True)
    (sdk / "setup.py").write_text("setup(version='" + observed["sdk_version"] + "')")
    (sdk / "simcentralconnect/simcentralconnect.py").write_bytes(b"original test asset")
    assemblies = tmp_path / "assemblies"
    assemblies.mkdir()
    (assemblies / "SimCentral.Client.Auto.dll").write_bytes(b"original test asset")
    monkeypatch.setattr(importlib.metadata, "version", lambda _: observed["pythonnet"])
    identity = runtime_identity(sdk, assemblies, observed["netfx"], observed["assembly_version"])
    assert identity["sdk_version"] == "10.0.1" and identity["pythonnet"] == "3.0.5"
    assert identity["assembly_version"] == observed["assembly_version"]
    assert len(identity["sdk_sha256"]) == len(identity["assembly_sha256"]) == 64


@pytest.mark.ac("PBI-005-02:AC1")
def test_recorded_live_proof_is_bound_to_current_adapter_code():
    """Changing physical code invalidates live proof instead of reusing a stale pass."""
    path = Path(__file__).parent / "fixtures/aveva_observed_runtime.json"
    observed = json.loads(path.read_text(encoding="utf-8"))
    assert adapter_code_digest() == observed["adapter_sha256"]


@pytest.mark.ac("PBI-005-02:AC6")
def test_read_only_inputs_are_checked_again_after_execution(tmp_path):
    """An original model or library changed during a run invalidates its proof."""
    original = tmp_path / "example.simx"
    original.write_bytes(b"original fixture")
    expected = {original: file_digest(original)}
    verify_read_only_assets(expected)
    original.write_bytes(b"changed fixture")
    with pytest.raises(SourceError, match="changed"):
        verify_read_only_assets(expected)


class ScopedCalls:
    """Assert that writes and structural queries remain rooted at the owned identity."""

    def call(self, manager, method, *args, timeout_ms=30000):
        """Check exact bound arguments; no simulator or physical mutation exists here."""
        assert timeout_ms == 30000
        if method == "Query":
            assert args[1] == ["orion-test", "FC1"]
            return {"variable": []}
        assert args[0] == "orion-test" and manager == "IVariableManager"
        return True


@pytest.mark.ac("PBI-005-02:AC6")
def test_operations_are_scoped_to_owned_model():
    """The internal facade binds model writes and queries without guessing an association."""
    access = OwnedModelAccess(ScopedCalls(), "orion-test", time.monotonic() + 600)
    assert access.call("IVariableManager", "SetVariableValue", "FC1.SP", 15000.0, "kg/h") is True
    assert access.query(("FC1",), "variable", ("name",)) == []
