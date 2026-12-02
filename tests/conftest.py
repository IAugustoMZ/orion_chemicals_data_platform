"""Shared pytest hooks: record the acceptance criterion each test proves (ADR-0023)."""

from __future__ import annotations

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    """Require explicit opt-in and trusted paths for licensed workstation-only tests."""
    group = parser.getgroup("aveva")
    group.addoption("--aveva-live", action="store_true", help="run licensed AVEVA host checks")
    group.addoption("--aveva-sdk-root", help="trusted local simcentralconnect package parent")
    group.addoption("--aveva-model", help="trusted installed G2 detailed-engineering model")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Copy every ``ac`` marker into the test's JUnit properties.

    `sdd item verify` reads those properties to know which criteria have a passing test.

    Args:
        items: the collected tests.
    """
    for item in items:
        if item.get_closest_marker("aveva_live") and not config.getoption("--aveva-live"):
            item.add_marker(
                pytest.mark.skip(reason="requires explicit --aveva-live and licensed SDK")
            )
        for marker in item.iter_markers("ac"):
            item.user_properties.append(("ac", str(marker.args[0])))
