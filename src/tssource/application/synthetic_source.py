"""Orchestrate deterministic native source values with bounded memory and no vendor access."""

import sys

from tssource.application.signal_draws import SignalDraws
from tssource.application.synthetic_stream import SyntheticSamples, SyntheticTrajectory
from tssource.domain.process_source.capabilities import SourceCapabilities, validate_request
from tssource.domain.process_source.contract import SourceContract
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.inputs import SyntheticInputs
from tssource.domain.process_source.model import BackendKind, ContinuationKind, SourceOperation
from tssource.domain.process_source.provenance import SourceProvenance
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.result import SourceContinuation, SourceResult
from tssource.domain.process_source.synthetic.identity import (
    configuration_hash,
    process_labels,
    profile_hash,
)
from tssource.domain.process_source.synthetic.profile import CHANNELS, SOURCE_ID
from tssource.domain.process_source.synthetic.state import (
    SyntheticState,
    restore_state,
)
from tssource.domain.process_source.time import ElapsedUnit, TimeBasis, TimeWindow

CAPABILITIES = SourceCapabilities(
    BackendKind.SYNTHETIC,
    (SourceOperation.GENERATE,),
    (1_000_000,),
    ContinuationKind.NATIVE,
)


class GenerateSynthetic:
    """Implement ProcessSource with injected counter innovations and immutable native state."""

    def __init__(self, draws: SignalDraws) -> None:
        """Require a deterministic draw port; construct no adapter or external resource here."""
        self._draws = draws

    def execute(
        self,
        request: SourceRequest,
        continuation: SourceContinuation | None = None,
    ) -> SourceResult:
        """Validate all work before draws, then return a repeatable stream and final state.

        A bounded numerical prepass computes the immutable final continuation. Consumption
        repeats the same pure trajectory to avoid buffering a day of samples or mutating the
        result after return. At most one instant and 21 driver-history values are retained.
        """
        contract = SourceContract(
            SOURCE_ID,
            tuple(c.point for c in CHANNELS),
            TimeBasis(request.origin, ElapsedUnit.SECONDS),
        )
        validate_request(request, contract, CAPABILITIES)
        inputs = request.inputs
        if (
            not isinstance(inputs, SyntheticInputs)
            or inputs.profile_id != "reference-v1"
            or inputs.parameters
        ):
            raise SourceError("synthetic source supports reference-v1 with no custom parameters")
        # Hidden dependencies are always evaluated, so their work also counts against the cap.
        if request.experiment_duration_us // request.grid_us * len(CHANNELS) > 2_000_000:
            raise SourceError("evaluated sample count including dependencies exceeds the limit")
        identity = configuration_hash(request, inputs)
        incoming = _incoming(request, continuation, identity)
        end_index = TimeWindow(request.origin, request.window.end).duration_us // 1_000_000
        trajectory = SyntheticTrajectory(self._draws, inputs.seed, incoming, end_index)
        final = incoming
        for current in trajectory.states():
            final = current
        if final is None:
            raise SourceError("synthetic trajectory did not advance")
        state = SourceContinuation(
            BackendKind.SYNTHETIC,
            ContinuationKind.NATIVE,
            identity,
            end_index * 1_000_000,
            final.parameters(),
        )
        provenance = SourceProvenance(
            BackendKind.SYNTHETIC,
            BackendKind.SYNTHETIC,
            BackendKind.SYNTHETIC,
            "reference-v1/schema-1",
            sys.version.split()[0],
            profile_id=inputs.profile_id,
            model_hash=profile_hash(),
            seed=inputs.seed,
        )
        count = request.window.duration_us // request.grid_us * len(request.point_ids)
        return SourceResult(
            contract,
            request,
            provenance,
            request.window,
            SyntheticSamples(trajectory, request),
            count,
            process_labels(request),
            state,
        )


def _incoming(
    request: SourceRequest,
    continuation: SourceContinuation | None,
    identity: str,
) -> SyntheticState | None:
    """Reject foreign, stale or incorrectly positioned state before computing any draw."""
    start_us = (
        request.experiment_duration_us
        - TimeWindow(request.window.start, request.experiment_end).duration_us
    )
    if continuation is None:
        if start_us:
            raise SourceError("nonzero synthetic window requires native continuation state")
        return None
    if (
        continuation.backend is not BackendKind.SYNTHETIC
        or continuation.kind is not ContinuationKind.NATIVE
        or continuation.configuration_hash != identity
        or continuation.position_us != start_us
        or not start_us
    ):
        raise SourceError("incompatible synthetic continuation configuration or position")
    state = restore_state(continuation.values)
    if (state.index + 1) * 1_000_000 != start_us:
        raise SourceError("synthetic state index does not match continuation position")
    return state
