"""Portable smoke checks for the explicitly selected vendor runtime boundary."""

import sys

import pytest

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.runtime import load_sdk


def test_missing_sdk_is_actionable_before_runtime_import(tmp_path, monkeypatch):
    """An invalid trusted root must not initialize .NET or discover another backend."""
    monkeypatch.setattr(sys, "platform", "win32")
    with pytest.raises(SourceError, match="SDK"):
        load_sdk(tmp_path, tmp_path)


def test_non_windows_is_explicit(tmp_path, monkeypatch):
    """Portable machines get a native error before importing proprietary modules."""
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(SourceError, match="Windows"):
        load_sdk(tmp_path, tmp_path)
