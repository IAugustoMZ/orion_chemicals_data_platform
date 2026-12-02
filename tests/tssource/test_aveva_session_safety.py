"""Reject unsafe preparation before any SDK model mutation is dispatched."""

import pytest

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.session import SdkSession


class NoCalls:
    """Fail the test if invalid input reaches even a read-only vendor operation."""

    def call(self, *args, **kwargs):
        """No request should pass validation in these negative fixtures."""
        raise AssertionError("invalid preparation reached SDK")


def test_existing_output_is_not_overwritten(tmp_path):
    """A capability proof needs a fresh directory to preserve failed-attempt evidence."""
    with pytest.raises(SourceError, match="fresh"):
        SdkSession(NoCalls(), tmp_path / "source.simx", tmp_path, {}).prepare()


def test_unsafe_model_never_reaches_import(tmp_path):
    """XML declarations are rejected before a simulator can see the input."""
    model = tmp_path / "source.simx"
    model.write_bytes(b"<!DOCTYPE a><Simulation/>")
    with pytest.raises(SourceError, match="DTD"):
        SdkSession(NoCalls(), model, tmp_path / "out", {}).prepare()
