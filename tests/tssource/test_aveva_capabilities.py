"""Smoke checks of physical completion rules; real SDK recordings are added after live proof."""

import pytest

from tssource.domain.process_source.aveva_capability import (
    AvevaFrame,
    verify_restoration,
    verify_step,
)
from tssource.domain.process_source.errors import SourceError


@pytest.mark.parametrize("time", [0.0, -1.0, 0.5, 2.0])
def test_unconfirmed_one_second_step_is_rejected(time):
    """Dispatch, stalled time, reversal and an unsupported cadence cannot supply a sample."""
    before = AvevaFrame(0.0, 1.0, (1.0,), (True, True, True))
    after = AvevaFrame(time, 1.0, (1.0,), (True, True, True))
    with pytest.raises(SourceError):
        verify_step(before, after)


def test_failed_input_or_solver_is_not_a_clean_frame():
    """The third solved flag alone cannot hide missing required inputs."""
    with pytest.raises(SourceError):
        AvevaFrame(0.0, 1.0, (1.0,), (False, True, True))


@pytest.mark.parametrize(("time", "values"), [(1.0, (1.0,)), (0.0, (2.0,)), (0.0, (1.0, 2.0))])
def test_snapshot_acknowledgement_cannot_hide_failed_restoration(time, values):
    """The observed stale-clock failure stays a regression regardless of SDK booleans."""
    baseline = AvevaFrame(0.0, 1.0, (1.0,), (True, True, True))
    restored = AvevaFrame(time, 1.0, values, (True, True, True))
    with pytest.raises(SourceError):
        verify_restoration(baseline, restored)
