"""Implement ADR-0039 counter normals without mutable RNG state or catalogue streams."""

import hashlib
import json
import math
from functools import lru_cache


@lru_cache(maxsize=128)
def _prefix(seed: int, identity: str, purpose: str) -> bytes:
    """Cache only bounded immutable key prefixes; never cache draws or mutable RNG state."""
    return (
        json.dumps(
            [1, "reference-v1", seed, identity, purpose], separators=(",", ":"), ensure_ascii=True
        ).encode("ascii")[:-1]
        + b","
    )


class CounterSignalDraws:
    """Use canonical schema-1 keys and Box-Muller mapping in the supported interpreter."""

    def normal(self, seed: int, identity: str, purpose: str, index: int) -> float:
        """Map two open-interval 52-bit uniforms to one finite standard normal draw."""
        key = _prefix(seed, identity, purpose) + str(index).encode("ascii") + b"]"
        digest = hashlib.sha256(key).digest()
        first = ((int.from_bytes(digest[:8], "big") >> 12) + 0.5) / 2**52
        second = ((int.from_bytes(digest[8:16], "big") >> 12) + 0.5) / 2**52
        return math.sqrt(-2 * math.log(first)) * math.cos(2 * math.pi * second)
