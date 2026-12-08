"""Bound every coherent-read SDK request by the remaining read and pilot budgets."""

import time

from tssource.domain.process_source.errors import SourceError
from tssource.infrastructure.aveva.boundary import VendorCalls


class BoundedCalls:
    """Decorate native vendor calls so multiple waits cannot evade one absolute deadline."""

    def __init__(self, calls: VendorCalls, deadline: float) -> None:
        """Receive a trusted boundary and a monotonic deadline supplied by its owned session."""
        self._calls = calls
        self.deadline = deadline

    def call(self, manager: str, method: str, *args: object, timeout_ms: int = 30000) -> object:
        """Dispatch once with the remaining budget; timeout never authorizes a mutation retry."""
        remaining = int((self.deadline - time.monotonic()) * 1000)
        if remaining <= 0:
            raise SourceError(
                "physical read deadline reached",
                operation=method,
                category="timeout",
                known_state="outcome_unknown",
            )
        return self._calls.call(manager, method, *args, timeout_ms=min(timeout_ms, remaining))
