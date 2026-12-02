"""Fingerprint the explicitly selected local binding, assembly and interpreter."""

import ast
import importlib.metadata
import platform
from pathlib import Path

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.probe_artifacts import file_digest


def runtime_identity(
    sdk_root: Path, assembly_root: Path, netfx: str, assembly_version: str
) -> dict[str, str]:
    """Read actual package metadata without executing its setup file or inspecting licences."""
    setup = ast.parse((sdk_root / "setup.py").read_text(encoding="utf-8-sig"))
    versions = [
        keyword.value.value
        for node in ast.walk(setup)
        if isinstance(node, ast.Call)
        for keyword in node.keywords
        if keyword.arg == "version"
        and isinstance(keyword.value, ast.Constant)
        and isinstance(keyword.value.value, str)
    ]
    if len(versions) != 1:
        raise SourceError("SDK version metadata is absent or ambiguous")
    return {
        "python": platform.python_version(),
        "pythonnet": importlib.metadata.version("pythonnet"),
        "sdk_version": versions[0],
        "netfx": netfx,
        "assembly_version": assembly_version,
        "sdk_sha256": file_digest(sdk_root / "simcentralconnect/simcentralconnect.py"),
        "assembly_sha256": file_digest(assembly_root / "SimCentral.Client.Auto.dll"),
    }
