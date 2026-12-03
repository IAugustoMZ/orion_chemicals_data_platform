"""A small innovation port keeps randomness outside the pure reference process."""

from typing import Protocol


class SignalDraws(Protocol):
    """Address independent standard normal innovations by stable logical identity."""

    def normal(self, seed: int, identity: str, purpose: str, index: int) -> float:
        """Return one repeatable native normal for schema/profile/seed/identity/purpose/index."""
        ...
