"""Bind live evidence to adapter code and the trusted installed SDK/library source assets."""

import ast
import hashlib
import json
from pathlib import Path

from tssource.infrastructure.aveva.probe_artifacts import file_digest


def probe_fingerprints(
    sdk_root: Path, installation: Path
) -> tuple[dict[str, str], dict[Path, str]]:
    """Return portable code/source-package fingerprints and read-only asset checks.

    Installed library source files are fingerprinted as a package; this is not a claim
    that every library is used or that a repository's loaded definitions are identical.
    Actual loaded library names are also recorded by the session inventory.
    """
    package = Path(__file__).resolve().parents[2]
    code = _code_files(package)
    libraries = sorted((installation / "Data/SimCentral Examples/Libraries").glob("*.libx"))
    vendor = [
        sdk_root / "setup.py",
        sdk_root / "simcentralconnect/__init__.py",
        sdk_root / "simcentralconnect/simcentralconnect.py",
        installation / "Scripting/DotNetFwk/SimCentral.Client.Auto.dll",
    ]
    assets = {path: file_digest(path) for path in [*code, *libraries, *vendor]}
    runtime = {
        "adapter_sha256": adapter_code_digest(),
        "library_sources_sha256": _digest({path.name: assets[path] for path in libraries}),
        "library_fingerprint_scope": "installed source package; loaded names recorded separately",
    }
    return runtime, assets


def adapter_code_digest() -> str:
    """Check a recorded live proof against current code without any vendor installation."""
    package = Path(__file__).resolve().parents[2]
    digests = {
        path.relative_to(package).as_posix(): hashlib.sha256(
            path.read_text(encoding="utf-8").encode("utf-8")
        ).hexdigest()
        for path in _code_files(package)
        if path.name != "bootstrap.py"
    }
    wiring = (package / "bootstrap.py").read_text(encoding="utf-8")
    entry = next(
        node
        for node in ast.parse(wiring).body
        if isinstance(node, ast.FunctionDef) and node.name == "run_aveva_probe"
    )
    digests["bootstrap.py:run_aveva_probe"] = hashlib.sha256(
        (ast.get_source_segment(wiring, entry) or "").encode("utf-8")
    ).hexdigest()
    return _digest(digests)


def _code_files(package: Path) -> list[Path]:
    """Include the complete current probe implementation, with stable relative identities."""
    return [
        package / "bootstrap.py",
        package / "application/aveva_capabilities.py",
        package / "domain/process_source/aveva_capability.py",
        package / "domain/process_source/point.py",
        package / "domain/process_source/validation.py",
        package / "domain/process_source/errors.py",
        package / "domain/plant/model.py",
        *sorted(Path(__file__).parent.glob("*.py")),
    ]


def _digest(values: dict[str, str]) -> str:
    """Hash an ordered native identity manifest without copying proprietary content."""
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode("utf-8")).hexdigest()
