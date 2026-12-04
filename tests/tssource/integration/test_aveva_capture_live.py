"""Actual one-hour physical pilots; portable AC markers deliberately belong elsewhere."""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tssource.bootstrap import run_aveva_capture, run_aveva_probe


@pytest.mark.aveva_live
def test_two_real_one_hour_pilots_from_prepared_baseline(request):
    """Prepare current native state, capture twice and retain actual numerical evidence."""
    sdk_value = request.config.getoption("--aveva-sdk-root")
    model_value = request.config.getoption("--aveva-model")
    if not sdk_value or not model_value:
        pytest.fail("--aveva-live requires explicit --aveva-sdk-root and --aveva-model")
    sdk, model = Path(sdk_value).resolve(), Path(model_value).resolve()
    installation = model.parents[3]
    workspace = Path(__file__).resolve().parents[3]
    attempt = workspace / ".cache/aveva-runs" / ("pilot-" + uuid.uuid4().hex[:12])
    prepared, output = attempt / "prepared", attempt / "capture"
    print("AVEVA_PILOT_ATTEMPT=" + str(attempt), flush=True)
    run_aveva_probe(sdk, installation, model, prepared)
    result = run_aveva_capture(
        sdk, installation, prepared, output, datetime(2026, 1, 1, tzinfo=UTC)
    )
    assert result["physical_acceptance"] == result["repeatability"] == "passed"
    report = json.loads((output / "truth/aveva-pilot/report.json").read_text(encoding="utf-8"))
    assert len(report["runs"]) == 2
    assert all(run["samples"] == 36000 for run in report["runs"])
    print("AVEVA_PILOT_EVIDENCE=" + str(output), flush=True)
