"""Load an explicitly trusted local SDK under .NET Framework, only on physical requests."""

from __future__ import annotations

import importlib
import struct
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import cast

from tssource.domain.process_source.errors import SourceError


def load_sdk(sdk_root: Path, assembly_root: Path) -> ModuleType:
    """Load the external package without installing or copying it into the project.

    Args:
        sdk_root: trusted package parent containing ``simcentralconnect/__init__.py``.
        assembly_root: matching installed ``Scripting/DotNetFwk`` directory.

    Raises:
        SourceError: unsupported host, absent SDK/runtime, or conflicting loaded package.
    """
    if sys.platform != "win32" or struct.calcsize("P") != 8:
        raise _unavailable("64-bit Windows is required")
    root = sdk_root.resolve()
    if not (root / "simcentralconnect" / "__init__.py").is_file():
        raise _unavailable("provide the matching local SDK package root")
    if not (assembly_root / "SimCentral.Client.Auto.dll").is_file():
        raise _unavailable("provide the matching installed SDK assembly directory")
    previous = sys.modules.get("simcentralconnect")
    if previous is not None and Path(previous.__file__ or "").resolve().parent.parent != root:
        raise _unavailable("another SDK is loaded; start a fresh Python process")
    try:
        pythonnet = importlib.import_module("pythonnet")
        cast(Callable[[str], None], pythonnet.load)("netfx")
        sys.path[:0] = [str(root), str(assembly_root.resolve())]
        return importlib.import_module("simcentralconnect")
    except (ImportError, RuntimeError, OSError) as error:
        raise _unavailable(
            "install the optional aveva group and verify netfx compatibility"
        ) from error


def _unavailable(action: str) -> SourceError:
    """Return a bounded native diagnostic without vendor exception contents."""
    return SourceError(
        "AVEVA SDK unavailable",
        operation="connect",
        category="unavailable",
        known_state="not_connected",
        corrective_action=action,
    )
