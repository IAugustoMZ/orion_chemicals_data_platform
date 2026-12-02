"""Keep dynamic .NET values and bounded task waits outside application contracts."""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any, Protocol, cast

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.runtime import load_sdk
from tssource.infrastructure.aveva.runtime_identity import runtime_identity


class VendorCalls(Protocol):
    """Keep task/runtime conversion replaceable by permitted recorded SDK results."""

    def call(self, manager: str, method: str, *args: object, timeout_ms: int = 30000) -> object:
        """Return one JSON-native response to a bounded, explicitly authorized call."""
        ...


def await_task(task: object, operation: str, timeout_ms: int) -> object:
    """Observe one dispatched task; never retry or mistake timeout for cancellation."""
    dynamic = cast(Any, task)
    try:
        if dynamic is None or not dynamic.Wait(timeout_ms):
            raise SourceError(
                "AVEVA operation did not confirm completion",
                operation=operation,
                category="timeout",
                known_state="outcome_unknown",
                corrective_action="inspect the owned session and confirm idle before retry",
            )
        return cast(object, dynamic.Result)
    except SourceError:
        raise
    except Exception as error:
        raise SourceError(
            "AVEVA SDK operation failed",
            operation=operation,
            category="sdk_failure",
            known_state="outcome_unknown",
            corrective_action="inspect the local diagnostic and owned session before retry",
        ) from error


class SdkBoundary:
    """Translate SDK tasks to native JSON values and retain a minimal operation trace.

    The session adapter owns authorization; this private boundary owns runtime conversion.
    No SDK object escapes it. Construction is explicit and connects to the normal session.
    """

    def __init__(self, sdk_root: Path, assembly_root: Path) -> None:
        """Load only the supplied roots and establish a bounded local connection."""
        sdk = load_sdk(sdk_root, assembly_root)
        task = sdk.connect(
            {
                "ClientApp": "orion-capability",
                "Timeout": 30000,
                "EnableApiLogging": False,
                "WaitOnSolve": True,
                "WaitForNoSimulationActivity": True,
                "WaitOnMessageQueueUpdate": True,
                "UpdateDefaultSnapshot": False,
            }
        )
        self._client = cast(Any, await_task(task, "connect", 30000))
        self._json = importlib.import_module("Newtonsoft.Json").JsonConvert
        self.trace: list[dict[str, object]] = []
        self.identity = runtime_identity(
            sdk_root,
            assembly_root,
            str(importlib.import_module("System").Environment.Version),
            str(self._client.GetType().Assembly.GetName().Version),
        )

    def call(self, manager: str, method: str, *args: object, timeout_ms: int = 30000) -> object:
        """Make one authorized adapter call and return JSON-native factual results."""
        try:
            service = self._client.GetService(manager)
            task = getattr(service, method)(*args)
            raw = await_task(task, method, timeout_ms)
            payload = str(self._json.SerializeObject(raw))
        except SourceError:
            raise
        except Exception as error:
            raise SourceError(
                "AVEVA call could not confirm an outcome",
                operation=method,
                category="sdk_failure",
                known_state="outcome_unknown",
            ) from error
        if len(payload.encode("utf-8")) > 2 * 1024 * 1024:
            raise SourceError("SDK metadata exceeds two MiB", operation=method)
        value = cast(object, json.loads(payload))
        self.trace.append({"manager": manager, "method": method, "result": value})
        return value

    def disconnect(self) -> None:
        """Detach this client after preserving its owned models; no global close is used."""
        await_task(self._client.Disconnect(), "disconnect", 30000)
