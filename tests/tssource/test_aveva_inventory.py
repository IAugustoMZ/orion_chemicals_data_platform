"""Verify credible channel roles against the permitted actual SDK metadata recording."""

import json
from pathlib import Path

import pytest

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.inventory import discover_points


class RecordedMetadata:
    """Return only the observed factual metadata; no vendor model definitions are stored."""

    def __init__(self):
        """Load the actual ten-channel native unit/type inventory."""
        path = Path(__file__).parent / "fixtures/aveva_observed_metadata.json"
        self.controllers = json.loads(path.read_text(encoding="utf-8"))["controllers"]

    def query(self, path, kind, fields):
        """Confirm the metadata operation stays on reviewed controller resources."""
        assert kind == "variable" and fields == ("name", "vartype", "uom")
        return self.controllers[path[0]]


@pytest.mark.ac("PBI-005-02:AC3")
def test_observed_channels_keep_real_units_and_distinct_roles():
    """Five ideal PVs, two setpoints and three outputs are ten channels, not ten sensors."""
    points = discover_points(RecordedMetadata())
    assert len(points) == 10
    assert [p.unit for p in points[:3]] == ["kg/s", "kg/s", "fraction"]
    assert points[3].unit == "K" and points[6].unit == "kPa"
    assert sum(p.role == "ideal_measurement" for p in points) == 5
    assert sum(p.role == "controller_setpoint" for p in points) == 2
    assert sum(p.role == "controller_output" for p in points) == 3
    assert all(p.expected_interval_seconds == 1 for p in points)


@pytest.mark.parametrize("fault", ["missing", "unit", "type"])
def test_missing_or_ambiguous_metadata_does_not_invent_a_binding(fault):
    """A native point binding needs actual type/unit evidence."""
    metadata = RecordedMetadata()
    if fault == "missing":
        metadata.controllers["FC1"] = []
    elif fault == "unit":
        metadata.controllers["FC1"][0]["uom"] = None
    else:
        metadata.controllers["FC1"][0]["vartype"] = "Unreviewed"
    with pytest.raises(SourceError):
        discover_points(metadata)
