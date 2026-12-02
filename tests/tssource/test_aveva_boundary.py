"""A timeout leaves a mutation outcome unknown and must not cause an implicit retry."""

import pytest

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.boundary import await_task


class PendingTask:
    """Represent a task whose server operation has not confirmed completion."""

    def Wait(self, milliseconds):  # noqa: N802
        """Report a bounded observation timeout without claiming server cancellation."""
        assert milliseconds == 30_000
        return False


@pytest.mark.ac("PBI-005-02:AC5")
def test_timeout_preserves_unknown_outcome():
    """A timed-out mutation needs inspection of the owned state before another attempt."""
    with pytest.raises(SourceError) as caught:
        await_task(PendingTask(), "RunSingleStep", 30_000)
    assert caught.value.category == "timeout"
    assert caught.value.known_state == "outcome_unknown"
