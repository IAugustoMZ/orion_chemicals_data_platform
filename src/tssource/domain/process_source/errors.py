"""Handled source failures retain the operation and safe corrective context."""

from tssource.domain.errors import TssourceError


class SourceError(TssourceError):
    """Report invalid/unavailable source work without substituting another backend."""

    def __init__(
        self,
        message: str,
        *,
        operation: str = "validate",
        category: str = "invalid_source",
        known_state: str = "not_started",
        corrective_action: str = "correct the source request and retry",
    ) -> None:
        """Keep native diagnostics while exposing a short handled-error message."""
        self.operation = operation
        self.category = category
        self.known_state = known_state
        self.corrective_action = corrective_action
        super().__init__(f"{operation}: {message}; {corrective_action}")
