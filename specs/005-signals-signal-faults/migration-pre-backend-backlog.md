# Historical clean-renderer backlog before backend revision

This is migration history, not active work or approval to build. The current backlog
implements the portable/optional-AVEVA PRD. Original card numbers below are historical.

# Backlog · 005 · Signals and process behaviours

> **Phase 2 · Plan**, closed by **G2 · Backlog approved** (both of us approve).
> The backlog lives in the repository as Markdown (ADR-0012); this file is its part for this
> dossier. How to fill it: [lifecycle, phase 2](../../harness/lifecycle.md#phase-2-plan).

## Epics

| Epic | Outcome | PRD goals |
|---|---|---|
| E1 | Repeatable, related process signals from the fictional plant | Process-like values; chunk reproducibility; sampling context |

## Features

| Feature | User capability | Epic | Cards |
|---|---|---|---|
| F1 | Render points on an explicit grid without changing capture policies | E1 | 01 |
| F2 | Compare stationary, transient, cyclical and discrete process behaviours | E1 | 02, 03 |

## Work items

All new paths and class names below are proposals for G3/G4. Existing paths were inspected.
These cards do not authorise implementation before G4. Every card follows Poetry, typed and
documented Python, pure domain rules, application `typing.Protocol` ports and wiring only in
`src/tssource/bootstrap.py`. Existing NumPy may implement a draw port; no new runtime library
is proposed, and no numerical-library types cross into domain/application.

Rendering uses explicit UTC-aware instants, an origin-anchored grid and half-open intervals.
Chunk calls are consecutive slices of one scenario with unchanged origin, seed and configuration;
state carries the current process, delayed-driver history and random streams explicitly. Saving that
state and restoring it must reproduce uninterrupted rendering. Independent random seeking is
not required: to reconstruct an arbitrary interval, a future caller can replay from scenario
origin or restore an earlier saved state. Durable checkpoint storage belongs to acquisition.
Comparisons use concatenated ordered values and deduplicated labels, not chunk grouping.

### Realism and scenario policy

The default engineering acceptance fixture remains deliberately simple so each effect can be
checked exactly. A separate, explicitly selected mixed-operation profile supplies the realistic
evaluation fixture. It combines concurrent legitimate operating changes on one point and
across related points. Isolated tests diagnose mathematics; they do not define all operating
data. Both profiles are versioned typed inputs; YAML authoring and evidence publication
belong to proposed 007. Sensor defects and their overlap policy belong to proposed 006.

Realism here means coherent synthetic behaviour: equipment/measurement-specific operating
centres, variability and response speeds; shared disturbances with declared gains and delays;
noise correlated through time; and concurrent operating-mode transitions and process influences.
Engineering min/max values bound clean signals but do not imply normal operating ranges. The
generic 50%-centre/2%-noise protocol below is a diagnostic fixture, not the default for all tags.
G4 will declare the profile table and composition rules; no calibration to a real plant or
numerical physics simulation is claimed. These choices preserve the earlier G2 feedback.

The agreed [split](scope-review.md) retains cards 01-03 below. Original cards 04-07 are
preserved verbatim in [migration-deferred-cards.md](migration-deferred-cards.md): 04-06
move to proposed 006, and 07 plus the former YAML/interface approach move to proposed 007.
Their original IDs are historical references, not active 005 cards. Numerical operations
accept validated typed parameters for those later callers without importing a YAML parser,
CLI, fault implementation or file writer into this dossier's renderer.

The [Tennessee Eastman reference dataset](https://doi.org/10.11583/DTU.13385936.v1) supplies
external context for testing operating modes, setpoint changes and transitions. It is a
simulation benchmark, not evidence that our parameter choices match an industrial plant.

All verification files below are proposed additions. Every AC gets a passing test marked
`@pytest.mark.ac("PBI-005-NN:ACn")`; run its files with `poetry run pytest`, followed by
`poetry run sdd item verify 005 NN`. RT17/RT28 contributions supply synthetic fixtures only.

### PBI-005-01 · Stable rendering grid, profiles and independent random streams

- **Feature:** F1.
- **Serves:** RT17 (policy preservation), RT28 (traceable evaluation inputs).
- **Size:** M.
- **Depends on:** none; uses the merged plant and time core.
- **Context:** Plant points declare ranges, types and capture policies but have no renderer.
  Random draws consumed according to chunk size would change later experiments when batching
  changes, so establish deterministic streams before adding process behaviours.
- **What:** An in-memory renderer taking plant, selected points, scenario origin, period, grid,
  seed and versioned configuration. Samples retain point ID, UTC instant, value, scan class
  and nullable expected interval. Supply a bounded stationary baseline and continuation state.
- **How:**
  1. Reuse `Plant`, `Instrument`, `Driver` and `ScanClass` in
     `src/tssource/domain/plant/model.py`, and `PlantBuilder` in `domain/plant/builder.py`.
  2. Propose `src/tssource/domain/signals/model.py` for immutable `SignalProfile`,
     `RenderRequest`, `SignalSample` and `RenderState`. Validate times, grid alignment,
     finite parameters, point IDs and nonnegative seed before producing values.
  3. Propose `src/tssource/application/signals.py` with `RenderSignals` and `SignalDraws`
     port, and `infrastructure/signal_draws.py` for stable point/purpose streams. Existing
     `infrastructure/naming_draws.py` is a precedent; do not reuse catalogue draw domains or
     process-randomised string hashes. Preserve stream state across consecutive calls.
  4. Keep recurrence in pure `domain/signals/stationary.py`, with innovations passed in.
     Preserve instrument metadata and range-bound clean values without reading a clock.
     Make continuation state serialisable as native immutable values, without file I/O here.
- **Out of scope:** Other process behaviours, sensor faults, CLI and acquisition cadence.
- **Acceptance criteria (EARS):**
  - AC1: When the same scenario repeats, the renderer shall return identical ordered samples
    and final continuation state. (RT28)
  - AC2: When a 24-hour scenario uses one-hour or six-hour chunks, the renderer shall return
    identical concatenated samples and final state. (RT28)
  - AC3: When an unrelated point is added or request order changes, the renderer shall preserve
    each existing point's values. (RT28)
  - AC4: When periodic, exception and lab points are evaluated, the renderer shall retain
    their original scan classes and nullable expected intervals. (RT17)
  - AC5: If times are naive/non-UTC, bounds reversed, grid invalid, point IDs unknown or
    parameters nonfinite, then rendering shall fail before producing samples. (RT28)
  - AC6: When the stationary fixture uses seeds 17 and 29, the renderer shall produce
    different noisy values within each point's engineering range. (RT28)
  - AC7: When continuation state is saved as native values and restored in a new renderer,
    subsequent samples and final state shall equal an uninterrupted run. (RT28)
  - AC8: When rendering returns samples, the result shall retain the effective seed,
    origin/period/grid, profile version and parameters, and actual plant/selected-point
    counts sufficient to repeat the request without inferring acquisition counts. (RT28)
- **Verification:** `tests/tssource/domain/test_signal_request.py` (AC4/5),
  `tests/tssource/application/test_render_signals.py` (AC1/2/3/6/7/8).

### PBI-005-02 · Stationary relationships and first-order setpoint responses

- **Feature:** F2.
- **Serves:** RT28 (declared signal-fixture inputs).
- **Size:** M.
- **Depends on:** 01.
- **Context:** Related points need shared influences without identical values. Fixed protocols
  prevent correlations and response checks from depending on a conveniently selected seed.
- **What:** Mean reversion, shared-driver relationships and first-order setpoint response in
  engineering units, with private setpoint-event labels and equipment-specific profiles.
- **How:**
  1. Propose `src/tssource/domain/signals/relationships.py` and `response.py`. Bind existing
     `ControlLoop` IDs and equipment `driver_id` to gains, positive time constants and
     independent noise. First-order responses approach declared in-range operating points.
     Declare transport delays on relationships; retain their history in continuation state.
  2. Propose `ProcessLabel` in `domain/signals/labels.py`: point ID, kind, UTC interval and
     parameters. Expose labels separately from value-only results.
  3. Proposed stationary protocol: seed 17, one-second grid, 24 hours, first default-plant loop
     by sorted ID, no faults/transients, centre at 50% of span, stationary noise scale at 2%
     of span and mean-reversion time constant 60 seconds. Declare driver gains/noise before
     testing; do not search seeds. Assess the noiseless response separately from noise.
  4. Propose `src/tssource/domain/signals/profiles.py` for versioned operating centres, noise
     scales and time constants keyed by equipment class and measurement. Distinguish normal
     operating bounds from engineering ranges. Use temporally correlated innovations plus
     independent measurement noise; do not assign every tag the diagnostic fixture's profile.
     The inherited positive correlation target applies only to its declared reference loop;
     other relationships use their declared sign, gain and delay, not a universal correlation.
- **Out of scope:** Feedback-control accuracy, plant calibration and sampling-policy changes.
- **Acceptance criteria (EARS):**
  - AC1: When the stationary protocol runs, each clean series shall remain in range with mean
    within 2% of engineering span of its configured centre. (RT28)
  - AC2: When a noiseless setpoint changes, its response shall be within 5% of the commanded
    change of the target after five declared time constants. (RT28)
  - AC3: When the declared stationary loop fixture runs, PV/controller-output Pearson value
    correlation shall be between 0.3 and 0.9 inclusive. (RT28)
  - AC4: When the same fixture's first differences are compared, their Pearson correlation
    shall be strictly greater than zero and less than one. (RT28)
  - AC5: When a setpoint event spans chunks, rendering shall preserve its values and single
    private label under one-hour and six-hour partitions. (RT28)
  - AC6: When the same declared noiseless disturbance drives two related points, their
    responses shall follow each configured gain and delay at onset and interior checkpoints
    within 1e-9 of engineering span. (RT28)
  - AC7: When mixed-operation profiles are selected for all default-plant equipment classes,
    each numeric point shall resolve to a declared versioned operating profile rather than
    an implicit midpoint/noise/time-constant fallback. (RT28)
- **Verification:** `tests/tssource/domain/test_signal_response.py` (AC2),
  `tests/tssource/application/test_signal_relationships.py` (AC1/3/4/5/6),
  `tests/tssource/domain/test_signal_profiles.py` (AC7). Record all protocol
  parameters and fail on zero-variance series rather than accepting undefined correlations.

### PBI-005-03 · Campaigns, operating events, cycles and discrete states

- **Feature:** F2.
- **Serves:** RT17 (preserved policy), RT28 (declared process inputs).
- **Size:** M.
- **Depends on:** 02.
- **Context:** Trips and campaign changes are legitimate process events. Quality experiments
  need their known causes kept distinct from sensor defects across time chunks.
- **What:** Campaign shifts/ramps, trips/restarts, slow degradation, daily/weekly patterns,
  boolean alarms and integer operating modes, with private process labels.
- **How:**
  1. Propose pure strategies in `src/tssource/domain/signals/events.py`, `cycles.py` and
     `states.py`, parameterised by event instants, ramp durations, slopes and cycle phases.
  2. Apply legitimate events to the clean reference in a declared deterministic
     composition order. Bound clean values to ranges. Reuse instrument `data_type` and
     measurement definitions from existing `src/tssource/domain/plant/profiles.py`.
  3. Keep alarms boolean and `control_mode` in 0/1/2. Preserve capture policies; a state
     transition label does not itself schedule an acquisition event.
  4. Declare a mixed-operation timeline with mode-specific operating targets and overlapping
     campaign/ramp, degradation and cyclical influences. A trip overrides running targets;
     restart resumes through a declared response, rather than jumping to the last value.
     Preserve shared-driver relationships through transitions; use labelled process events
     without deriving synthetic alarm behaviour from sensor-defect truth.
- **Out of scope:** Exception filtering, laboratory result scheduling and physics simulation.
- **Acceptance criteria (EARS):**
  - AC1: When isolated campaign, trip/restart and degradation fixtures run, clean values shall
    match their declared piecewise target, ramp, stopped/restarted state or slope at boundaries
    and interior checkpoints within 1e-9 of engineering span. (RT28)
  - AC2: When isolated daily/weekly fixtures run, deterministic components shall repeat after
    86,400/604,800 seconds respectively within 1e-9 of span. (RT28)
  - AC3: When discrete fixtures run, samples shall preserve allowed boolean/integer states and
    original capture policies. (RT17)
  - AC4: When all behaviour families are exercised, every configured process event shall have
    one private label with point ID, kind, UTC interval and parameters. (RT28)
  - AC5: When events start/end on chunk boundaries, the renderer shall preserve bounded clean
    values and labels under one-hour and six-hour partitions. (RT28)
  - AC6: When the mixed-operation timeline combines a campaign ramp, degradation and a trip,
    clean values shall follow the declared composition and restart response with labels for
    all contributing events. (RT28)
  - AC7: When the mixed-process fixture runs with seeds 17, 29 and 43, its samples, process
    labels and final state shall remain identical across one-hour/six-hour partitions
    and restoration of native continuation state. (RT28)
  - AC8: When process-labelled results are requested, the value-sample projection shall
    contain no process-event kind, parameters or label payload. (RT28)
- **Verification:** `tests/tssource/domain/test_process_events.py` (AC1/4),
  `tests/tssource/domain/test_signal_cycles.py` (AC2),
  `tests/tssource/domain/test_signal_states.py` (AC3),
  `tests/tssource/application/test_process_chunks.py` (AC5/6/7),
  `tests/tssource/application/test_process_labels.py` (AC8).

## Order and dependencies

Build 01 first: chunk stability and stream isolation affect every later behaviour. Card 02
settles the statistical protocol and typed relationships. Card 03 adds concurrent process
behaviours and proves the combined renderer with separate labels. Build sequentially 01-03;
later fault and YAML dossiers consume these contracts after their own reviews.

```mermaid
flowchart LR
    P01["01 Stable rendering"] --> P02["02 Relationships and responses"]
    P02 --> P03["03 Process behaviours"]
```

The dependency chain establishes stable rendering before relationship and process composition.
Nodes represent backlog work rather than tools, so no technology logo applies.

**Coverage:** RT17 appears in 01 and 03; RT28 appears in every card. These fixtures do not
complete platform completeness or capacity proof. RT01/RT36 remain constraints: fictional local
inputs only, no industrial connections or credentials. Existing time-core contracts remain
unchanged. Every process behaviour in the revised PRD is assigned. All nine fault kinds and
the YAML/evidence workflow remain assigned to later dossiers in the migration record.

## Definition of done

Every item is done only when: its acceptance criteria are verified by tests, G5 passes, the
documentation upkeep in [architecture-upkeep.md](../../harness/architecture-upkeep.md) is done,
and the teaching guide explains it.

Both people approve each card's current text before its build on its own feature branch.
`sdd item verify` must pass before commit, push and pull request; a person merges. Split an
oversized card before individual approval without silently dropping criteria.

The approved revised PRD stays unchanged. G3 reviews the callable interface; G4 settles numerical algorithms,
contracts, defaults and ADRs within the PRD's 50-line execution-spec limit. Propose a dossier
split if the scope cannot be specified clearly within that limit. Do not draft later-phase
artifacts before their gates allow them.

The teaching guide explains random streams, the statistical protocol, the separate process-label
projection, delayed relationships and concurrent process semantics. Final validation includes
isolated mathematical checks, mixed-process profiles over seeds 17/29/43, and exact
continuation/chunk determinism checks. Numerical profile parameters and tolerances are frozen
at G4, before generating results; do not retune them to obtain passing output. Combined
process/fault evidence and its wider statistical protocol remain in proposed 007.
No industrial accuracy, capacity, publication-latency or investigation-time claim follows.
