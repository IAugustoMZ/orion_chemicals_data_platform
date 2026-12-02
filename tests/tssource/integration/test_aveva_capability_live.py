"""Actual licensed capability proof; this is deliberately separate from portable AC markers."""

import json
import uuid
from pathlib import Path

import pytest

from tssource.bootstrap import run_aveva_probe


@pytest.mark.aveva_live
def test_owned_g2_step_and_two_restorations(request):
    """Connect, inventory, step and restore real native state on a private owned copy."""
    sdk_value = request.config.getoption("--aveva-sdk-root")
    model_value = request.config.getoption("--aveva-model")
    if not sdk_value or not model_value:
        pytest.fail("--aveva-live requires explicit --aveva-sdk-root and --aveva-model")
    sdk, model = Path(sdk_value).resolve(), Path(model_value).resolve()
    installation = model.parents[3]
    if not (installation / "Scripting/DotNetFwk/SimCentral.Client.Auto.dll").is_file():
        pytest.fail("the model must be under the explicitly selected installed example tree")
    workspace = Path(__file__).resolve().parents[3]
    output = workspace / ".cache/aveva-runs" / ("live-" + uuid.uuid4().hex[:12])
    result = run_aveva_probe(sdk, installation, model, output)
    assert len(result.stepped) == len(result.restored) == 2
    assert len(result.baseline.values) == 10
    metadata = json.loads((output / "prepared.json").read_text(encoding="utf-8"))
    assert metadata["status"] == "complete" and metadata["restore_count"] == 2
    assert metadata["baseline_name"] == "orion-initial"
    assert metadata["original_unchanged"] and metadata["unrelated_sessions_unchanged"]
    assert metadata["runtime"]["sdk_version"] == "10.0.1"
    assert metadata["product_version"].startswith("10.0.1+")
    print("AVEVA_LIVE_EVIDENCE=" + str(output))
