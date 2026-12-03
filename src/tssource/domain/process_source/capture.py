"""Native capture metadata binds completed source history to bounded immutable content."""

from dataclasses import dataclass

from tssource.domain.process_source.capabilities import SourceCapabilities, validate_request
from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import AvevaInputs, SyntheticInputs
from tssource.domain.process_source.model import BackendKind, ContinuationKind, SourceOperation
from tssource.domain.process_source.provenance import SourceProvenance
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.time import TimeWindow
from tssource.domain.process_source.validation import digest, integer

MAX_METADATA_BYTES = 2 * 1024 * 1024
MAX_ROW_BYTES = 16 * 1024
MAX_CAPTURE_BYTES = 512 * 1024 * 1024
SAMPLES_FILE = "samples.jsonl"
LABELS_FILE = "process-labels.jsonl"
MANIFEST_FILE = "manifest.json"
EXECUTION_FILE = "execution.json"


@dataclass(frozen=True, slots=True)
class CaptureMetadata:
    """Describe a complete generation slice and both canonical data-file fingerprints."""

    contract: SourceContract
    request: SourceRequest
    provenance: SourceProvenance
    actual: TimeWindow
    sample_count: int
    label_count: int
    samples_hash: str
    samples_bytes: int
    labels_hash: str
    labels_bytes: int
    state_hash: str | None = None

    def __post_init__(self) -> None:
        """Reject false coverage, contradictory source identity and unbounded declarations."""
        validate_generation(
            self.contract, self.request, self.provenance, self.actual, self.sample_count
        )
        # Every JSONL row occupies at least one byte, so the file cap also bounds row counts.
        integer(self.label_count, "capture label count", maximum=MAX_METADATA_BYTES)
        for value in (self.samples_hash, self.labels_hash):
            digest(value, "capture file hash")
        if self.state_hash is not None:
            digest(self.state_hash, "capture state hash")
        integer(self.samples_bytes, "sample file size", 1, MAX_CAPTURE_BYTES)
        integer(self.labels_bytes, "label metadata size", maximum=MAX_METADATA_BYTES)
        if self.samples_bytes + self.labels_bytes > MAX_CAPTURE_BYTES:
            raise SourceError("capture files exceed the approved total byte limit")


def validate_generation(
    contract: SourceContract,
    request: SourceRequest,
    provenance: SourceProvenance,
    actual: TimeWindow,
    sample_count: int,
) -> None:
    """Reject unsupported/inconsistent source work before publication creates any directory."""
    if request.backend is BackendKind.REPLAY:
        raise SourceError("capture requires original generation, not another replay")
    kind = (
        ContinuationKind.NATIVE
        if request.backend is BackendKind.SYNTHETIC
        else ContinuationKind.SESSION
    )
    capabilities = SourceCapabilities(
        request.backend,
        (SourceOperation.GENERATE, SourceOperation.CAPTURE),
        (request.grid_us,),
        kind,
    )
    validate_request(request, contract, capabilities)
    if actual != request.window:
        raise SourceError("accepted capture must cover its complete generation slice")
    if (
        provenance.requested_backend is not request.backend
        or provenance.origin_backend is not request.backend
    ):
        raise SourceError("capture provenance does not identify its original source")
    expected = actual.duration_us // request.grid_us * len(request.point_ids)
    integer(sample_count, "capture sample count", 1, 2_000_000)
    if sample_count != expected:
        raise SourceError("capture sample count does not match its grid and selected points")
    _reproduction_inputs(request, provenance)


def _reproduction_inputs(request: SourceRequest, provenance: SourceProvenance) -> None:
    """Do not accept a manifest that identifies different generation inputs than its request."""
    inputs = request.inputs
    if isinstance(inputs, SyntheticInputs):
        matched = inputs.seed == provenance.seed and inputs.profile_id == provenance.profile_id
    elif isinstance(inputs, AvevaInputs):
        matched = (
            inputs.model_id == provenance.model_id and inputs.baseline_id == provenance.baseline_id
        )
    else:
        matched = False
    if not matched:
        raise SourceError("capture provenance conflicts with the original generation inputs")
