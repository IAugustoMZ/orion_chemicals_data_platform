"""Backend identity and reproduction metadata cannot hide substitution or invent physics."""

from dataclasses import dataclass

from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import SourceParameter, validate_parameters
from tssource.domain.process_source.model import BackendKind
from tssource.domain.process_source.validation import digest, integer, text


@dataclass(frozen=True, slots=True)
class SourceProvenance:
    """Describe effective generation independently of a later replay operation."""

    requested_backend: BackendKind
    effective_backend: BackendKind
    origin_backend: BackendKind
    generator_version: str
    runtime_version: str
    profile_id: str | None = None
    model_id: str | None = None
    model_hash: str | None = None
    mapping_hash: str | None = None
    baseline_id: str | None = None
    baseline_hash: str | None = None
    seed: int | None = None
    capture_id: str | None = None
    versions: tuple[SourceParameter, ...] = ()

    def __post_init__(self) -> None:
        """Require honest backend-specific identities and native reproducibility metadata."""
        self._backend_identity()
        self._identifiers()
        self._generation_inputs()
        validate_parameters(self.versions)

    def _backend_identity(self) -> None:
        """Record actual generation identity without substituting a backend on failure."""
        modes = (self.requested_backend, self.effective_backend, self.origin_backend)
        if any(not isinstance(mode, BackendKind) for mode in modes):
            raise SourceError("provenance backend must be explicitly declared")
        if self.requested_backend is not self.effective_backend:
            raise SourceError("effective backend cannot substitute for requested backend")
        if self.origin_backend is BackendKind.REPLAY:
            raise SourceError("origin backend must identify actual generation, not replay")
        if self.effective_backend is BackendKind.REPLAY:
            if self.capture_id is None:
                raise SourceError("replay provenance requires capture identity")
        elif self.origin_backend is not self.effective_backend:
            raise SourceError("generation backend must match its origin")

    def _identifiers(self) -> None:
        """Validate version labels and optional canonical content hashes."""
        text(self.generator_version, "generator version")
        text(self.runtime_version, "runtime version")
        for label, value in (
            ("profile id", self.profile_id),
            ("model id", self.model_id),
            ("baseline id", self.baseline_id),
        ):
            if value is not None:
                text(value, label)
        for label, value in (
            ("model hash", self.model_hash),
            ("mapping hash", self.mapping_hash),
            ("baseline hash", self.baseline_hash),
            ("capture id", self.capture_id),
        ):
            if value is not None:
                digest(value, label)

    def _generation_inputs(self) -> None:
        """A seed is meaningful only for synthetic generation, including its replay."""
        if self.origin_backend is BackendKind.SYNTHETIC:
            if self.seed is None or self.profile_id is None:
                raise SourceError("synthetic provenance requires profile and effective seed")
            integer(self.seed, "effective seed")
        elif self.seed is not None or self.model_id is None:
            raise SourceError("physical provenance requires a model and has no synthetic seed")
