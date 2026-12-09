# Backlog · 005 · Portable process time series with optional AVEVA

> **Phase 2 · Plan**, closed by **G2 · Backlog approved** (both reviewers).
> [Lifecycle](../../harness/lifecycle.md#phase-2-plan) · [approved PRD](prd.md).

## Epics

| Epic | Outcome | PRD goals |
|---|---|---|
| E1 | Explicit, portable clean-source contracts with honest provenance | Portable generation/reproduction; explanations and sizing context |
| E2 | Verified physical trajectories from the licensed workstation | Installed automation; coupled process capture |

## Features

| Feature | Capability | Epic | Cards |
|---|---|---|---|
| F1 | Validate source selection, capabilities, identities and sampling policies | E1 | 01 |
| F2 | Prove the installed SDK and map a credible dynamic model | E2 | 02 |
| F3 | Generate a bounded seeded reference process without AVEVA | E1 | 03, 07 |
| F4 | Preserve and replay accepted private captures | E1 | 04 |
| F5 | Capture concurrent physical process changes with completion checks | E2 | 05, 07 |
| F6 | Invoke and validate the three modes with separate acceptance evidence | E1, E2 | 06, 07 |

## Work items

Cards 01-06 replace the former clean-renderer backlog. Its text is preserved in
[migration-pre-backend-backlog.md](migration-pre-backend-backlog.md); original fault/evidence
cards remain in [migration-deferred-cards.md](migration-deferred-cards.md). Historical card
numbers do not identify the revised work. Cards 01-06 are merged. Card 07 addresses the
two independent G6 review findings within the existing source contracts; it awaits the
revised G2 structure review and its own content-bound approvals. Leave `progress.yaml`
harness-managed. Future fault and YAML/MCP dossiers retain their scope.

The original six cards' source/test paths and types were settled at G3/G4. Card 07 names
existing implementation paths and proposes no new interface or source contract. Existing
`domain/plant/model.py`, `application/plant.py`, `domain/errors.py`, `infrastructure/plant_json.py`,
`infrastructure/naming_draws.py`, `interfaces/cli/app.py` and `bootstrap.py` were inspected.
New paths are under `src/tssource/` unless stated otherwise. Domain code uses only the standard
library; application ports are `typing.Protocol`; numerical/vendor/file adapters stay in
infrastructure; wiring/environment access stays in bootstrap. Every module/function/class
has a docstring and strict types. Python is Poetry-managed. No implementation before G4.

Every AC below gets a passing test marked `@pytest.mark.ac("PBI-005-NN:ACn")`. Each card names
its proposed verification files. Run those files with `poetry run pytest`, then
`poetry run sdd item verify 005 NN`. A skipped test is not a passed AC. Ordinary CI must work
without the SDK; local licensed integration evidence is separately required.

The existing card verifier treats skipped AC-marked tests as failures, and CI invokes it.
Use portable AC-marked adapter/contract regressions with permitted recorded SDK interactions
for the physical cards, plus separately selected real licensed integration tests without
those AC markers. Obtain and review recordings from the actual adapter/model run before
claiming physical completion; invented traces cannot stand in for it. Link each AC to its
live result as well as its portable regression. Record adapter-code/model/settings digests,
builds and raw-run evidence location; adapter or model changes invalidate matching live proof.
CI checks the current adapter against the recorded boundary; it does not claim to rerun APS.
Do not bypass `sdd item verify`, change the harness or mark a skipped live check successful.
G4 fixes exact schemas, API signatures, numerical profiles/tolerances, timeouts, resource
limits and optional dependency packaging before implementation. Do not tune them to output.

### Validation depth and primary goal

AVEVA feasibility is the primary outcome to pursue, not a best-effort extra. Synthetic
success keeps portable work useful but cannot close the physical objective. Investigate
SDK/runtime compatibility, normal session availability, model/library dependencies,
dynamic initialization, snapshot coverage and step/read semantics before declaring a
blocker. Record meaningful attempts, results and next hypotheses. Retry safely only after
establishing the previous mutation's outcome; never bypass licensing, modify unrelated
simulations or substitute synthetic data. Human gates and the verification loop limit apply.

Keep tests concise and smoke-oriented, as requested in G2 review. Use a small set of
representative fixtures and parameterized failure cases, not a combinatorial matrix.
A smoke scenario may carry several AC markers when it demonstrates each criterion.
Every listed AC and identified failure branch still needs a passing check. Do not write
tests that merely mirror implementation or claim exhaustive simulator correctness.

| Smoke group | What it establishes | Important failure checks |
|---|---|---|
| Source request | Backend, mapping, UTC and policy metadata | Invalid input or unsupported capability rejected before side effects |
| Connection and step | Credible channels, solved time and baseline restore | Missing SDK/session, timeout, unsupported step; unrelated sessions preserved |
| Synthetic run | Coupled response, concurrent labels, chunk/state equality | Invalid profile; no vendor dependency |
| Capture and replay | Integrity/provenance, exact values, bounded history | Partial/corrupt/unsafe capture, wrong cursor, end-of-history |
| Physical pilot | Confirmed input times, coherent grid, repeatability | Stalled/rolled-back time, incoherent reads, nonconvergence; no substitute rows |
| Portable invocation | Runs without AVEVA; distinct source outcomes | Visible AVEVA failure, no failover or private-label leakage |

Use short fixtures for isolated smoke/failure checks and the PRD's required durations/seeds
for acceptance. The one-step capability smoke precedes the full-hour physical pilot;
reducing test detail does not remove either deliverable or the real live proof.

### PBI-005-01 · Source contracts, explicit backend selection and point mappings

- **Feature:** F1.
- **Serves:** RT02, RT17, RT28.
- **Size:** M.
- **Depends on:** none; merged plant and time core.
- **Context:** A caller needs a clean-value boundary shared by synthetic generation, AVEVA
  capture and replay. A common interface must not imply identical physics, solver state or
  history. Other machines must not import the vendor runtime just to validate a request.
- **What:** Immutable requests, source contracts, point mappings, samples, separate process
  labels, provenance and explicit capability descriptions; portable default selection and
  validation before side effects.
- **How:**
  1. Propose `domain/process_source/model.py`, `mapping.py` and `capabilities.py` for
     `BackendKind`, `SourceContract`, `SourcePoint`, `SourceRequest`, `CleanSample`,
     `ProcessLabel`, `SourceProvenance` and `SourceCapabilities`. Reuse instrument types,
     scan policies and nullable intervals from `domain/plant/model.py`.
  2. Define typed `ProcessSource` and `CaptureStore` role-specific ports in
     `application/process_source.py`. Common results expose native values and validity;
     backend-specific state handles stay explicit rather than promising universal serialization.
  3. Validate nonnegative synthetic seeds, UTC origin, finite parameters, half-open periods,
     positive aligned grid, unique mapped identities, units/types and supported operations.
     An elapsed simulation time maps to UTC using the explicit origin and recorded unit.
  4. Propose `application/source_selection.py` to resolve omitted backend to `synthetic` and
     reject unknown modes/capabilities. A bootstrap-supplied registry selects only the
     requested adapter; no discovery-time vendor imports, probing or automatic failover.
  5. Require contract owner, interface/schema version, fields, identity namespace, time basis,
     extraction bounds/concurrency, capture policy and available history. Distinguish a
     reviewed plant mapping from an explicitly separate simulation namespace.
- **Out of scope:** Algorithms, vendor calls, capture files, CLI syntax, YAML and sensor faults.
- **Acceptance criteria (EARS):**
  - AC1: When a source request omits its backend, selection shall resolve only `synthetic`. (RT02)
  - AC2: If a request has invalid time/grid/identity/unit/type/parameters or an unsupported
    capability, then validation shall reject it before invoking an adapter. (RT02)
  - AC3: When periodic, exception and lab points are mapped, the contract shall retain their
    scan policy and nullable expected interval without inferring arrivals from a grid. (RT17)
  - AC4: When a source contract is produced, it shall include owner/interface/fields/identity,
    time reference, bounds/concurrency, policy and available-history declarations. (RT02)
  - AC5: When backend provenance is produced, it shall identify requested/effective mode and
    effective reproducibility inputs without claiming another backend's fidelity. (RT28)
  - AC6: When a declared raw elapsed instant is mapped, its UTC value shall equal origin plus
    that elapsed duration while retaining the raw value and unit. (RT02)
  - AC7: If a mapping targets an unknown plant identity or incompatible unit/type, then it
    shall fail rather than infer an association. (RT02)
- **Verification:** Source-request smoke and parameterized invalid-input checks in
  `tests/tssource/test_source_contract.py` (AC1-AC7).

### PBI-005-02 · Bounded AVEVA capability proof and credible instrument inventory

- **Feature:** F2.
- **Serves:** RT02, RT28.
- **Size:** M.
- **Depends on:** 01.
- **Context:** APS and a matching SDK are present, but live connection, Dynamics, sampling and
  snapshot restoration are unproven. Many model variables do not establish realistic sensor
  coverage. Card 01 is merged: native source contracts, point/time validation, `SourceError`
  and lazy explicit selection now exist. Reuse those boundaries and resolve the physical
  risks before implementing a broad exporter.
- **What:** A supervised Python capability operation and private capability/inventory report
  for one owned fictional model copy; no full-hour dataset yet.
- **How:**
  1. Add `application/aveva_capabilities.py` with `InspectAveva` and an `AvevaSession` Protocol;
     `infrastructure/aveva/session.py` adapts the matching SDK into native typed results.
     Use the local paths and documented operations in [aveva-research.md](aveva-research.md),
     not guessed COM/OPC interfaces. Reuse card 01's `SourcePoint`, time mapping and
     `SourceError`; keep SDK objects behind the adapter. Use G4's optional Windows-only
     `pythonnet==3.0.5` group, explicit netfx loading and external SDK root.
  2. Isolate imports behind explicit AVEVA selection in bootstrap. Verify runtime/build and
     normal licensed session without inspecting licence files. Inventory installed C1 detailed
     engineering/G2 deethanizer candidates; select by dynamic readiness and instrument roles.
  3. Restrict all mutations to the disposable owned copy and allowlisted inputs. Restore its
     declared initial condition, execute a bounded single step and read actual time/status.
     Establish whether batched reads are coherent at a paused solved step. Do not interpret
     `RunDynamics` dispatch acknowledgement as completion or close unrelated simulations.
     Prefer G2 Detailed Engineering, using C1 only for a recorded model-specific reason.
     Follow the approved Process/Pro 1, FluidFlow and Dynamics initialization sequence;
     verify the one-second step and two baseline restorations under G4's deadlines.
  4. Report equipment and role counts for physical states, ideal measurements, controller
     PV/SP/output, actuators and analyzers. Choose about ten justified mapped channels across
     related equipment; identify inferred ideal measurements explicitly. Confirm model/output
     usage rights before creating reusable or redistributable fixtures.
     Verify the ten candidate controller channels in spec.md against live metadata; retain
     actual units and the mapping fingerprint. Export the owned dynamic `prepared.simx`
     and `prepared.json` privately with model/baseline/library/runtime identities.
  5. Convert missing dependencies, session/licence unavailability, timeout, unsupported grid
     or inadequate state restoration into bounded diagnostics. Do not substitute synthetic
     output or blindly retry a possibly completed mutation.
  6. Pursue the documented troubleshooting paths in the primary-goal policy above. A first
     failed attempt is a diagnostic, not the end of feasibility work. Escalate a specific
     proven constraint after safe investigation, preserving the attempt evidence.
- **Out of scope:** Remote service, MCP, arbitrary model synthesis, proprietary asset vendoring,
  live plants and full-hour capture. No claim of 2,050 physically simulated instruments.
- **Acceptance criteria (EARS):**
  - AC1: When invoked in the licensed Windows environment, the proof shall record actual
    product/SDK/runtime versions, connection status and discovered capabilities. (RT02)
  - AC2: When the selected owned model advances one dynamic step, the proof shall report
    actual before/after simulated times, solved state and coherent mapped values. (RT02)
  - AC3: When the model inventory is reviewed, it shall distinguish state variables from
    measurement/control roles and identify equipment/units for about ten selected channels. (RT28)
  - AC4: When the baseline is restored twice, the proof shall record actual restored time,
    selected values and state-coverage limitations rather than assume full solver reset. (RT02)
  - AC5: If the SDK/session/capability is unavailable or an operation times out, then the
    proof shall return a bounded diagnostic without invoking another backend. (RT02)
  - AC6: When the proof operates on its disposable model, unrelated model sessions and
    original model assets shall remain unchanged. (RT02)
- **Verification:** A connection/step/restore smoke plus representative unavailable/timeout
  cases in `tests/tssource/test_aveva_capabilities.py` (AC1-AC6), using permitted real-run
  recordings. Separately run `tests/tssource/integration/test_aveva_capability_live.py`
  without AC markers. Follow the shared recorded/live proof policy; if blocked after
  troubleshooting, continue portable work while keeping physical acceptance open.

### PBI-005-03 · Portable seeded reference-process generation

- **Feature:** F3.
- **Serves:** RT02, RT17, RT28.
- **Size:** M.
- **Depends on:** 01; performed after the capability risk has been assessed in 02.
- **Context:** Other developer machines and CI need new process-like data without AVEVA or an
  existing capture. A bounded reference process supplies coherent channels while explicitly
  making a different fidelity claim from the physical simulator. Cards 01 and 02 are merged:
  native request/result contracts exist, and the real G2 capability proof has demonstrated
  step/read and two baseline restorations. This card supplies the approved portable default;
  full-hour physical capture and exact replay remain cards 05 and 04 respectively.
- **What:** A ten-channel versioned reference profile, pure dynamics and deterministic
  continuation over a 24-hour fixture, with concurrent process influences and private labels.
- **How:**
  1. Add `domain/process_source/synthetic/profile.py`, `dynamics.py` and `state.py` for
     `ReferenceProcessProfile`, response/relationship rules and `SyntheticState`. Declare
     equipment roles, engineering/normal bounds, centres, gains, delays, time constants,
     shared disturbance and independent temporal variation exactly as frozen in spec.md's
     reference-v1 table. Reuse the existing `SourcePoint`, `SourceContract`, `SourceRequest`,
     `CleanSample`, `ProcessLabel`, `SourceProvenance` and `SourceResult` types; retain the
     `synthetic:reference-v1` namespace and each channel's declared type and scan policy.
  2. Add `application/synthetic_source.py` with `GenerateSynthetic` implementing the existing
     `ProcessSource.execute(request, continuation)` port and a small `SignalDraws` Protocol.
     `infrastructure/signal_draws.py` implements ADR-0039's standard-library SHA-256 counter
     keys and Box-Muller mapping, independent of catalogue NumPy streams. Wire the reusable
     factory only in bootstrap. Keep vendor/model/file dependencies out of this path.
  3. Implement exact-grid recurrence, delayed-driver history and explicit native immutable
     continuation state. A shared input plus a setpoint change overlap in the fixture.
     Keep process labels separate and anchor their identities to the logical experiment,
     not to chunk calls or seed. Carry validated numerical state through the existing
     `SourceContinuation` native parameter payload; reject incompatible configuration or
     position. Hidden driver/level dependencies remain evaluated when outputs are omitted.
     Preserve native integer pump mode and boolean alarm values. Apply the fixed shared
     step on [900,2700) seconds and flow-setpoint step on [1800,3600), with intervals clipped
     to the logical experiment. Preserve logical event identities across execution slices.
  4. Bound only synthetic clean values to its declared engineering ranges. Validate isolated
     noiseless gains/delays and the five-time-constant response separately from noisy runs.
     Do not impose a universal correlation band or claim closed-loop physical calibration.
  5. Validate requests before draws: reference-v1 only, one-second grid, known unique points,
     supported typed inputs and approved work bounds. Keep buffers within 3,600 instants;
     generated-on-request history must not claim an existing capture. Run the frozen 24-hour
     seeds 17/29/43 and exact one-hour/six-hour partition/native-restore comparisons without
     vendor assets. Add representative invalid-profile/grid/state checks to the same compact
     smoke suite. Update architecture, component/root README and teaching explanations in
     this card; no CLI or capture-store implementation yet.
- **Out of scope:** Full equipment-family renderer, physical solver, sensor-defect noise,
  YAML authoring, capture publication and actual acquisition schedules.
- **Acceptance criteria (EARS):**
  - AC1: When the reference profile runs for 24 hours, it shall produce the declared ten
    meaningfully described channels with finite in-range values and original policies. (RT17/RT28)
  - AC2: When a noiseless input changes, its first-order response shall be within 5% of the
    commanded change from its target after five declared time constants. (RT28)
  - AC3: When a shared noiseless disturbance runs, related channels shall follow their
    declared gains/delays at onset and checkpoints within 1e-9 of engineering span. (RT28)
  - AC4: When seed/inputs repeat under one-hour/six-hour partitions or restored native state,
    ordered values, private labels and final state shall match exactly. (RT28)
  - AC5: When point request order changes or an unrelated point is added, existing point
    trajectories shall remain identical. (RT28)
  - AC6: When seeds 17/29/43 run the same timeline, their noisy values shall differ while
    preserving the configured intervention labels and process constraints. (RT28)
  - AC7: When concurrent shared-input and setpoint events run, each event shall retain a
    single separate label with point, kind, UTC interval and parameters across chunks. (RT28)
  - AC8: When synthetic generation runs without any vendor installation, SDK or capture,
    it shall complete with synthetic provenance and native reproducibility inputs. (RT02)
- **Verification:** A seeded coupled-process smoke, a noiseless response check and a
  chunk/restore comparison in `tests/tssource/test_synthetic_source.py` (AC1-AC8).

### PBI-005-04 · Private capture integrity and exact read-only replay

- **Feature:** F4.
- **Serves:** RT02, RT17, RT28.
- **Size:** M.
- **Depends on:** 01, 03.
- **Context:** Portable reuse needs an accepted capture with declared history and provenance.
  A replay must not invent longer history, accept partial output as complete or require the
  original physical simulator. Cards 01-03 are merged: `SourceContract`, `SourceRequest`,
  `SourceResult`, `CaptureRef`, `SourceContinuation` and the small `CaptureStore` port exist.
  `GenerateSynthetic` now returns repeatable bounded streams and separate onset labels.
  Its profile-order samples must be canonicalized for the approved capture ordering; the
  writer must not change their values or request a second generation backend.
- **What:** A bounded private capture store, completion/integrity validation and a replay
  adapter returning exact logical rows and a validated continuation position.
- **How:**
  1. Add native capture metadata/validation under `domain/process_source/capture.py`,
     `application/capture.py` (`WriteCapture`, `ReplayCapture`) and small adapters rooted at
     `infrastructure/process_capture.py` (`PrivateCaptureStore`). Reuse existing source
     values and `CaptureStore.commit/read`; configure the concrete store with one explicit
     run directory through bootstrap rather than passing filesystem/vendor types inward.
     Use the schema-1 filenames already frozen in spec.md:
     `truth/process-capture/{samples.jsonl,process-labels.jsonl,manifest.json}`. Keep JSON
     UTF-8/LF with sorted keys, compact separators and no nonfinite values. Preserve native
     float/int/bool distinctions. Canonicalize samples by UTC then point ID within bounded
     instants, and labels by logical event start/ID; never materialize the whole capture.
  2. Record mapping/profile/model/state and generator versions, UTC origin, raw elapsed unit,
     grid, requested/actual coverage, sample counts/policies, configured interventions,
     requested/confirmed times and source hashes. Preserve original generation backend
     for replay; requested mode `replay` does not relabel source physics. Store measured
     execution duration/speed in private `execution.json`, separately from reproducible
     content fingerprints. Compute capture identity from the canonical manifest payload
     excluding its own `capture_id`; local paths, run IDs and wall time are diagnostic only.
     Persist separate process labels with their original identities and full logical
     intervals, not embedded in sample rows or rewritten for a replay selection.
  3. Reuse the staging, private-permission, symlink rejection and handled-error precedent in
     `infrastructure/plant_json.py`. Fresh output directories avoid overwriting accepted
     captures. A writer requires a fresh run destination; a reader opens an existing run
     without creating directories or changing its files. Check existing ancestors, fixed
     directories and files for symlinks/reparse redirects. POSIX private directories/files
     use 0700/0600; Windows retains the reviewed user-controlled ACL-inheritance boundary.
     Stage data first and publish a completion manifest last; readers verify hashes/counts
     before acceptance. Do not claim multi-file transactional publication.
  4. Validate bounded manifest/row counts and schema, IDs/types/units, sample key uniqueness,
     order and declared history. Reject a missing completion record, corruption, unsafe paths
     or partial grid. Reconcile every actual instant's selected point set and exact row
     count, retaining original units, raw time, validity and policy metadata. Apply the
     frozen 2 MiB JSON-metadata, 16 KiB JSONL-row, 512 MiB capture and source work bounds.
     Keep partial diagnostics separate from accepted capture entries; no failure may leave
     an accepted completion marker. Split serialization, integrity and path checks into
     small modules rather than expanding one adapter into the entire implementation.
  5. Replay performs no vendor calls or writes to the source capture. Its cursor binds to
     the capture hash, point selection and logical position. Overlong requests return only
     available rows with explicit coverage/end-of-history; never tile or silently interpolate.
     Declare recorded available history while retaining original generation provenance.
     Cursor validation binds capture identity, the normalized point set, grid and logical
     experiment bounds, excluding execution chunk length and point-request order. Emit
     each unchanged private label in its onset slice, matching the generator's logical-event
     convention across partitions. Empty intersections return zero rows and end-of-history.
     Reconcile a one-hour ten-channel capture against a six-hour request in the smoke suite;
     test exact typed rows/labels and restored cursors without loading any vendor dependency.
  6. Keep the existing consumer catalogue byte-for-byte unchanged, with all answer-bearing
     files confined to the capture's truth directory. Add AC1-AC8 tests in
     `tests/tssource/test_process_capture.py`, including corruption, unsafe-path, interrupted
     publication and incompatible-cursor cases. Update architecture/data-flow diagrams,
     root/component READMEs and teaching explanations; retain physical pilot and CLI wiring
     for cards 05 and 06. Run normal deterministic/item verification before PR delivery.
- **Out of scope:** Public event files, acquisition checkpoints, compression/retention service,
  dataset lineage, fault truth and broad answer-key leak guards.
- **Acceptance criteria (EARS):**
  - AC1: When a complete valid capture is committed, its private manifest shall reconcile
    sample/label counts, actual history, policies, provenance and content hashes. (RT02/RT28)
  - AC2: When the same logical capture is written twice, its canonical logical data and
    content fingerprints shall match despite output paths or execution timing. (RT28)
  - AC3: If staging fails, a destination is unsafe or a capture is partial/corrupt, then
    publication/reading shall reject it as an accepted completed capture. (RT02)
  - AC4: When an accepted capture is replayed with different partitions, selection order or
    restored cursor, its available logical values and separate labels shall match exactly. (RT28)
  - AC5: When a six-hour request targets a one-hour capture, replay shall report only its
    actual hour and end-of-history without fabricating further rows. (RT02)
  - AC6: When replay runs without AVEVA, it shall preserve capture-origin backend/hash and
    original scan policies including null exception/lab expected intervals. (RT17/RT28)
  - AC7: When a capture is produced or replayed beside the existing consumer catalogue,
    answer-bearing files shall remain private with catalogue bytes unchanged. (RT02)
  - AC8: If a cursor belongs to another capture or incompatible selection, then replay
    shall reject it before returning samples. (RT02)
- **Verification:** Capture/replay round-trip smoke plus parameterized corruption, unsafe
  path, cursor and history-boundary cases in `tests/tssource/test_process_capture.py` (AC1-AC8).

### PBI-005-05 · Confirmed AVEVA capture with concurrent interventions

- **Feature:** F5.
- **Serves:** RT02, RT17, RT28.
- **Size:** M.
- **Depends on:** successful 02 and 04.
- **Context:** A dispatch acknowledgement or repeated value read does not prove that Dynamics
  reached a requested sample time. Adaptive steps and rollback can produce incomplete history.
  Capture must preserve numerical evidence and requested/confirmed intervention instants.
- **What:** One accepted physical pilot capture from the reviewed ten-channel model, with
  overlapping supported interventions and a separately measured two-run repeatability result.
- **Refinement against merged cards 02/04:** Card 02 already provides `SdkSession`,
  `CoherentReader`, owned-model access, baseline restoration and private prepared artifacts.
  Its application `AvevaSession` port is specific to capability preparation/export; retain
  that contract and introduce a small capture-specific port for prepared-baseline execution
  and confirmed setpoint changes. Reuse native `AvevaFrame` values and coherent-read checks.
  Card 04 provides `WriteCapture`, `CaptureStore` and verified canonical publication/replay;
  route physical results through that store rather than introduce a second archive format.
- **Frozen pilot details:** Verify `prepared.simx`, `prepared.json` and `bindings.json`
  identities before importing a fresh owned execution copy. Capture exactly 3,600 instants
  in [0,3600), ten mapped channels per instant (36,000 samples per accepted run). At second
  60 apply `FC1.SP = 15000 kg/h`; at second 120 apply `TC2.SP = 120 C`, each held to the end.
  The discovered stored units are `kg/s` and `K`; use the SDK's explicit engineering-unit
  assignment and verify readback in the declared units. Do not relabel native values.
  Apply and confirm each due intervention before collecting that boundary's solved sample.
  Compare two baseline runs with exact time/keys/status and the G4 analog rule
  `abs(a-b) <= max(1e-6, 1e-6*max(abs(a),abs(b)))`; do not retune after seeing results.
- **Evidence boundary:** Capability card 02 proves two one-second advances/restorations;
  it does not yet prove either one-hour trajectory. Keep raw pilot diagnostics and model
  assets private. Portable AC regressions use permitted actual recordings with matching
  code/model/settings fingerprints; the separately selected live pilot has no AC markers.
  A stalled, failed or incomplete attempt retains diagnostics without a completed capture
  manifest. Record actual timings/size and the two-run comparison separately from content
  identity; a skipped live test cannot satisfy physical acceptance.
- **How:**
  1. Propose `application/aveva_capture.py` with `CaptureAveva` over card 02's session port
     and card 04's store. Split SDK stepping/variable mapping into small adapters under
     `infrastructure/aveva/`; only native validated values cross the application boundary.
  2. Restore the reviewed baseline on an owned model copy. Use the locally proven stepping
     path; verify actual simulated time and solved status before reading a coherent batch.
     Reject unsupported output grids instead of interpolating or timestamping by wall clock.
  3. Target one simulated hour at one-second output spacing, about ten mapped channels and
     at least two overlapping bounded inputs. If capability proof cannot support these,
     report the constraint and review the PRD before changing the acceptance target.
  4. Record intervention parameters, intended/confirmed simulated times and separate private
     labels. Do not clamp valid physical values to synthetic ranges. Include actual solver,
     dependency/library/model/baseline versions and timestep changes in provenance/diagnostics.
  5. Bound waits and cancellation; a timeout with unknown mutation completion does not allow
     blind retry. Failure/stall/nonconvergence produces incomplete diagnostics, no completed
     capture. Stop only the owned run; preserve unrelated sessions and baseline assets.
  6. Repeat twice from the declared baseline and compare values/time/status with engineering
     tolerances frozen at G4. Measure elapsed wall time, simulated coverage, throughput and
     file size as observed fixture inputs; do not project five-site capacity.
- **Out of scope:** Full-plant physical coverage, guaranteed bitwise fresh reruns, universal
  snapshot serialization, remote sharing, industrial writes and automatic fallback.
- **Acceptance criteria (EARS):**
  - AC1: When the approved physical pilot runs, its accepted capture shall contain exactly
    the requested mapped grid with unique solved-time sample keys. (RT02)
  - AC2: When its two interventions overlap, private records shall retain requested and
    confirmed application times, parameters and affected channels for each. (RT28)
  - AC3: If time stalls/rolls back, reads are incoherent, a step fails or a timeout occurs,
    then capture shall report failure/incompleteness without accepting substitute data. (RT02)
  - AC4: When two runs start from the declared baseline, their observed trajectories shall
    meet the independently fixed numerical repeatability protocol. (RT28)
  - AC5: When the capture report is read, it shall distinguish measured coverage/counts/size/
    duration from projections and identify the actual model/mapping/state/solver inputs. (RT28)
  - AC6: When physical samples exceed a declared synthetic range, capture shall preserve
    those samples with their actual physical-source provenance and status. (RT02)
  - AC7: When a licensed capture is completed, its mapped scan policies shall match the
    source contract without generating expected arrivals for lab/exception points. (RT17)
- **Verification:** Recorded pilot smoke plus representative stalled/failed/incoherent-step
  cases in `tests/tssource/test_aveva_capture.py` (AC1-AC7). Separately run the actual pilot
  and baseline-repeat check in `tests/tssource/integration/test_aveva_capture_live.py`,
  without AC markers. Follow the shared recorded/live proof policy.

### PBI-005-06 · Portable invocation, explicit failures and separate validation evidence

- **Feature:** F6.
- **Serves:** RT02, RT17, RT28.
- **Size:** M.
- **Depends on:** 03, 04; physical success evidence comes from 05 when available.
- **Context:** The domain already defines `BackendKind`, typed source requests/results,
  `SelectProcessSource`, bounded synthetic generation, explicit AVEVA capture and exact replay.
  The `tssource` CLI currently exposes plant/catalogue/benchmark commands and leaves `run`
  unimplemented; the source operations are not yet reachable through the approved interface.
  Users need to invoke those operations without coupling portable use to the licensed workstation.
  A failed physical request must stay failed, and portable CI evidence must remain distinct from
  evidence of a newly executed AVEVA integration.
- **What:** Thin Python invocation of the approved source operations, separate portable/live
  acceptance summaries and an end-to-end portability check with honest provenance.
- **How:**
  1. Reuse `resolve_backend` and `SelectProcessSource` for explicit backend selection and
     pre-factory request validation. Add the common invocation orchestration in
     `application/run_process_source.py` and wire lazy backend factories in `bootstrap.py`;
     vendor imports stay inside the AVEVA factory. Synthetic and replay operations do not
     probe the host or load the vendor runtime.
  2. Implement the approved thin `tssource source probe|capture|replay` commands in
     `interfaces/cli/app.py`, with the exact inputs and defaults in SPEC-005-B06. Preserve
     existing CLI conventions; map usage errors to exit 2 and unavailable/failed/incomplete
     operations to exit 1. Benchmark-only exit 3 does not apply. YAML and MCP remain excluded.
  3. Return the specified safe JSON summary: operation/status, requested and effective backend,
     profile/model or capture identity, replay's original backend/hash, counts, requested and
     actual coverage, and private result paths. Do not dump samples or labels by default.
     Missing or unusable AVEVA must be an explicit non-success with an action to start a new
     synthetic/replay request; never invoke either backend automatically.
  4. Verify imports, command help, normal test collection, 24-hour synthetic generation and
     replay in the supported Poetry/Compose environment without vendor packages, installation,
     models or a connection to the licensed machine. Use only original or redistribution-
     permitted portable fixtures; do not add proprietary assets to CI/images.
  5. Reconcile source contract, requested/actual values, labels, counts/policies and measured
     fixture inputs across the invocation path. Test that sample projections omit process-event
     kinds, parameters and label payloads. Keep numerical acceptance separate from execution
     timing and any later importance-ranked scenario/evidence workflow.
- **Out of scope:** MCP, YAML scenario language, sensor faults, remote host service,
  modifications to production acquisition and claimed platform-wide RT28 verification.
- **Acceptance criteria (EARS):**
  - AC1: When normal imports/help/test collection and portable generation/replay run without
    vendor dependencies, all portable operations shall complete without attempting vendor import
    or host probing. (RT02)
  - AC2: When a requested AVEVA operation is unavailable or fails, invocation shall return an
    explicit non-success outcome without a backend substitution or mixed-mode run. (RT02)
  - AC3: When source invocation reports a result, it shall identify requested/effective mode,
    reproducibility inputs and replay's original generation backend/hash when applicable. (RT28)
  - AC4: When acceptance summaries are produced, portable synthetic/replay checks and actual
    licensed physical checks shall have separate outcomes without counting skips as passes. (RT28)
  - AC5: When a portable 24-hour fixture is generated/captured/replayed, its ordered samples,
    separate labels and original policy metadata shall reconcile across the whole path. (RT17/RT28)
  - AC6: When value samples are projected to a downstream caller, the projection shall omit
    process-event kinds, parameters and label payloads. (RT02)
- **Verification:** Portable end-to-end smoke and explicit AVEVA-unavailable check in
  `tests/tssource/test_process_source_invocation.py` (AC1-AC6). Record the runtime context
  and link actual 02/05 live outcomes separately; pending physical evidence stays pending.

### PBI-005-07 · Correct event identity and calendar-boundary handling

- **Feature:** F3, F5, F6.
- **Serves:** RT02 (unambiguous source-event identity and handled invocation), RT28
  (reproducible experiment explanations with current-code evidence). Preserves RT17 policies.
- **Size:** M, including renewed licensed proof; the implementation correction is small.
- **Depends on:** 03, 04, 05, 06, all merged. Resolves G6 findings R1 and R2 in
  [validation.md](validation.md#code-review); reproductions are in
  [review evidence](evidence/g6-review.md).
- **Context:** `CaptureAveva._intervene` currently constructs IDs from only the pilot name,
  variable and relative second. Different experiment origins therefore share IDs despite
  different logical intervals. The approved shared event contract already requires origin,
  affected points, parameters and logical timing in identity. Separately,
  `synthetic.identity.process_labels` constructs fixed event timestamps before checking
  inclusion and clipping. A representable one-second experiment at
  `9999-12-31T23:50:00Z` raises an unhandled `OverflowError`. The card corrects these
  implementations of SPEC-005-B03/B05/B06; it does not relax approved contracts.
- **What:** Physical event IDs that distinguish logical experiments while remaining stable
  for identical reruns; calendar-safe synthetic label generation and handled CLI failures;
  unchanged readability of previously accepted captures; renewed proof for the changed code.
- **How:**
  1. In `src/tssource/application/aveva_capture.py`, derive physical event identity from
     canonical native logical inputs: fixture/profile identity, affected point IDs in stable
     order, UTC experiment origin, event kind, parameters and logical interval. Use the
     standard library and the existing domain label types. Exclude local paths, execution
     time, owned-session UUID and chunking. Keep requested/confirmed input times explicit.
     Do not change solver stepping, setpoints, cadence or numerical tolerances.
  2. In `src/tssource/domain/process_source/synthetic/identity.py`, decide onset inclusion
     and clip the logical event end using relative offsets before constructing absolute
     datetimes. Preserve onset-only emission, canonical normal-date IDs, intervals,
     parameters and separation from value samples. Exercise both an event outside a short
     request and an included event whose nominal end exceeds the calendar but whose clipped
     end is representable. Retain existing CLI usage handling for genuinely overflowing
     requested intervals in `src/tssource/interfaces/cli/source.py`.
  3. Add focused regressions in `tests/tssource/test_aveva_capture.py`,
     `tests/tssource/test_synthetic_source.py`, `tests/tssource/test_process_capture.py`
     and `tests/tssource/test_process_source_invocation.py`. Use native fakes only for
     orchestration assertions; label them as nonphysical. Preserve legacy label IDs when
     reading existing completed archives; do not recalculate or rewrite stored content.
  4. The physical pipeline fingerprint covers `application/aveva_capture.py`. Follow the
     existing proof policy: rerun the explicit current-code licensed capability/pilot path
     through `tests/tssource/integration/test_aveva_capture_live.py`, then refresh only
     permitted observations and measured provenance in
     `tests/tssource/fixtures/aveva_observed_pilot*.json` and any capability records whose
     code fingerprint changed. Keep raw proprietary artifacts private. Do not relabel old
     evidence with a new code hash, weaken digest checks or count a skipped live test as passed.
     If the licensed prerequisite is unavailable, retain a visible blocker and stop delivery.
  5. Update architecture/README explanations only where event semantics or evidence changed;
     record resolution and current proof in `validation.md`, review evidence and the teaching
     guide. Use the existing ADRs and source contracts; a newly required decision or contract
     change must return to specification review before implementation.
- **Out of scope:** New capture schema, migration or rewriting of old archives, altered
  source samples/policies/numerical model, changes to solver targets/tolerances, faults,
  scenario language, deployment, dependencies or harness/approval behavior.
- **Acceptance criteria (EARS):**
  - AC1: When the same logical physical intervention is rerun from identical inputs in a
    fresh owned session/output, its ID shall remain identical; when its UTC origin, affected
    point identities, parameters or logical interval differ, its ID shall differ. (RT02/RT28)
  - AC2: When a corrected physical pilot emits labels, requested/confirmed times,
    parameters and affected points shall retain their approved meaning, and identical
    reruns shall still satisfy the frozen repeatability comparison. (RT02/RT28)
  - AC3: When a representable synthetic interval lies near the calendar maximum, label
    generation shall omit events outside its onset slice and clip included events to the
    logical experiment end without overflow, preserving normal-date event IDs and labels.
    (RT02/RT28)
  - AC4: When the CLI captures a representable short calendar-edge experiment, it shall
    complete and replay the declared samples; if the requested interval itself overflows,
    it shall return handled usage exit 2 without a traceback or output publication. (RT02)
  - AC5: When an existing completed capture containing legacy physical event IDs is replayed,
    its original rows, labels, provenance and capture identity shall be preserved without
    rewriting the archive or requiring vendor imports. (RT02/RT17/RT28)
  - AC6: When corrected physical acceptance is reported, permitted current-code recording
    regressions shall match fresh licensed capability/pilot evidence with two one-hour
    36,000-sample runs and the unchanged numerical protocol; portable and live outcomes
    shall remain separate and a skip shall not establish physical acceptance. (RT02/RT28)
- **Verification:** Mark portable tests with `PBI-005-07:AC1` through `AC6` in the files
  above; use `test_aveva_capture_recordings.py` for the renewed-recording portion of AC6.
  The explicit live test remains without AC markers. Run focused red/green regressions,
  the selected licensed test on the authorized workstation, then
  `poetry run sdd item verify 005 07` in the supported Linux Poetry environment. Retain
  existing full-day coverage, normal-date IDs and capture-integrity checks. Complete
  documentation upkeep and deliver one PR; a person merges. A later independent session
  rechecks R1/R2 before the G6 review can resume.

## Order and dependencies

01 establishes the shared contract. 02 addresses the highest external uncertainty before
committing to the physical exporter. 03 delivers the portable default, 04 adds accepted
capture/replay, 05 proves physical history, and 06 joins the supported invocation paths.
07 follows the merged source implementation and resolves the G6 contract/error findings
before dossier validation resumes. Renewed physical proof is part of its delivery.
Build cards sequentially, each on its approved feature branch with a human-merged PR.
Try hard to resolve 02 before declaring it blocked. If a genuine physical prerequisite
remains unavailable, continue portable 03/04/06 while recording 05 as pending, not passed.
This contingency may deliver 06 before 05; it does not close the primary AVEVA goal or
change physical acceptance. Resolve item-flow scheduling through the existing harness;
never edit progress by hand to skip a blocked card.

```mermaid
flowchart LR
    P01["01 Source contracts"] --> P02["02 Licensed capability proof"]
    P01 --> P03["03 Portable generation"]
    P03 --> P04["04 Capture and replay"]
    P02 --> P05["05 Confirmed physical capture"]
    P04 --> P05
    P03 --> P06["06 Invocation and acceptance"]
    P04 --> P06
    P05 -.->|"physical evidence when available"| P06
    P06 --> P07["07 Event identity and calendar corrections"]
```

Nodes are backlog deliverables, not tools; no tool logos apply. The arrows express required
contracts/evidence rather than parallel build authorization.

**Traceability:** RT02 appears in every card; RT17 in 01/03/04/05/06 and is preserved by 07;
RT28 appears in every card.
These are source-contract and experimental-fixture contributions, not full completeness or
capacity proof. RT01/RT36 constraints remain: only fictional offline model authoring, read-only
capture consumption, no live industrial endpoints or secrets. Prior bespoke correlation,
full equipment-family coverage and native AVEVA solver-state promises are not restored.

## Definition of done

Each card needs passing AC-marked tests, its deterministic G5 checks and `sdd item verify`,
current architecture/README documentation and an updated teaching guide. Both reviewers
approve each card's current text before build. Do not edit approvals/progress by hand;
a person merges each PR. The loop limit remains three consecutive failed verifications.

Teach source provenance, synthetic randomness/state, physical time/status checks, capture
integrity, exact replay and numerical rerun tolerances. Record real live evidence separately
from ordinary CI. No skipped physical test or synthetic pass proves the physical adapter.

G3 must review the external Windows-authoring versus Compose-consumption boundary and exact
invocation. G4 must settle schemas, dependency isolation, numerical/time/resource limits,
STRIDE, ADRs, plan and tasks. Keep the execution specification concise and complete,
organized by backlog card, as agreed in ADR-0037. Split on a distinct deliverable or
dependency rather than a document line count. No approved PRD edits, later-phase drafting
or implementation are authorized by this backlog alone.
