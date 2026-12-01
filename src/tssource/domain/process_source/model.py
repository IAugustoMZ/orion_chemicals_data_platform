"""Explicit backend and capability vocabulary prevents implicit source substitution."""

from enum import StrEnum


class BackendKind(StrEnum):
    """Identify the selected source implementation rather than its claimed fidelity."""

    SYNTHETIC = "synthetic"
    AVEVA = "aveva"
    REPLAY = "replay"


class SourceOperation(StrEnum):
    """Declare an operation before asking an adapter to perform side effects."""

    GENERATE = "generate"
    CAPTURE = "capture"
    REPLAY = "replay"
    PROBE = "probe"


class ContinuationKind(StrEnum):
    """Distinguish native state, capture positions and nonportable session handles."""

    NONE = "none"
    NATIVE = "native"
    CURSOR = "cursor"
    SESSION = "session"


class SourceStatus(StrEnum):
    """Keep completion, honest history end and incomplete generation distinct."""

    COMPLETE = "complete"
    END_OF_HISTORY = "end_of_history"
    INCOMPLETE = "incomplete"
