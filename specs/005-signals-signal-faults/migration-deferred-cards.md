# Historical cards deferred by the agreed scope split

These are the original combined-backlog cards 04-07, retained verbatim as migration
input. They are not active 005 work items or authority to build. Proposed 006 receives
cards 04-06; proposed 007 receives card 07 plus the YAML/interface decisions in the
former approach. New dossiers must refine and approve their own numbered cards.
See [scope-review.md](scope-review.md) and the revised [PRD](prd.md).

### PBI-005-04 · Explicit intervals and exact additive sensor defects

- **Feature:** F3.
- **Serves:** RT28 (declared defect parameters).
- **Size:** M.
- **Depends on:** 01.
- **Context:** A clean reference lets defect mathematics be tested independently of scheduling.
  Effects must be anchored to fault onset instead of restarting at chunk boundaries.
- **What:** Explicit fault definitions for spikes, bias, steps, drift and trends; private
  clean-reference values remain available for validation.
- **How:**
  1. Propose `src/tssource/domain/faults/model.py` for `FaultKind`, `FaultDefinition` and
     `FaultLabel`; `domain/faults/additive.py` for pure effects; and
     `src/tssource/application/faults.py` for `ApplyFaults` over clean samples.
  2. Bias is a fixed interval offset; step is an offset beginning at a declared onset; drift
     is rate times elapsed time from onset; trend is a declared start/end offset ramp; spikes
     occur at explicit grid instants. Effects end at the declared end or reset.
  3. Validate finite parameters, interval bounds, point identity and compatible numeric type
     before applying effects. Preserve out-of-range defective values instead of clipping.
     In overlap mode, sum active additive offsets in stable fault-ID order before applying
     nonadditive effects; preserve each fault's own onset and label.
- **Out of scope:** Random scheduling, noisy/oscillating faults, files and quality codes.
- **Acceptance criteria (EARS):**
  - AC1: When spikes, bias or steps are applied, affected values shall equal clean values plus
    declared offsets at exactly the configured instants. (RT28)
  - AC2: When drift/trend runs, its nonzero offset shall match the elapsed-time formula within
    1%, with exact zero at an onset configured to start at zero. (RT28)
  - AC3: When a sample lies outside a defect's half-open interval, that defect's contribution
    shall be zero while other active defects remain effective. (RT28)
  - AC4: When a defect exceeds an engineering range, the renderer shall retain that value.
    (RT28)
  - AC5: If parameters, intervals or target types are invalid, then application shall reject
    the definition before changing samples. (RT28)
  - AC6: When a defect spans chunks, its values and single label shall remain identical under
    one-hour and six-hour partitions. (RT28)
  - AC7: When bias, drift and spikes overlap on a point, values shall equal the clean reference
    plus all active offsets regardless of definition input order. (RT28)
- **Verification:** `tests/tssource/domain/test_additive_faults.py` (AC1/2/3/4/5/7),
  `tests/tssource/application/test_fault_chunks.py` (AC6).

### PBI-005-05 · Extra noise, saturation, oscillation and calibration reset

- **Feature:** F3.
- **Serves:** RT28 (declared defect parameters and random streams).
- **Size:** M.
- **Depends on:** 04.
- **Context:** Some defects replace observed values or clear previous error. Their semantics
  must stay distinct from additive faults and legitimate process changes.
- **What:** The remaining four fault kinds, completing all nine. Reset restores the
  contemporaneous clean signal, including legitimate process changes after defect onset.
- **How:**
  1. Propose `src/tssource/domain/faults/nonadditive.py`. Use card 01's draw port with a
     separate fault-purpose stream for extra noise. Saturation returns the declared fixed
     limit; oscillation adds amplitude times sine of elapsed-time phase.
  2. Accept oscillation periods 30 through 1,800 seconds. Validate amplitude, phase, noise
     scale and limits. Numerical faults target float points, excluding boolean/mode points.
  3. Model reset as a labelled instantaneous action terminating an earlier fault, rather than
     an overlapping active interval. Clear all active sensor effects on that point from reset
     until a later fault begins. Reset does not clear legitimate operating changes.
  4. In overlap mode, apply additive offsets, oscillation and extra noise before saturation;
     an active saturation fixes the observed value even while earlier effects remain labelled.
     Same-point simultaneous saturation faults are incompatible and rejected, not resolved
     by input order. Reset wins over definitions starting at the same instant; retain their
     labels as cancelled actions. G4 finalises stable IDs and the action/interval schema.
- **Out of scope:** Discrete-point defects and acquisition faults.
- **Acceptance criteria (EARS):**
  - AC1: When known noise draws are supplied, values shall equal clean values plus configured
    scaled draws. (RT28)
  - AC2: While saturation is active, affected samples shall equal its declared limit. (RT28)
  - AC3: When periods of 30/1,800 seconds run, oscillation offsets shall match the declared
    waveform within 1e-9 of amplitude at fixed phase checkpoints. (RT28)
  - AC4: When reset occurs during a persistent defect, samples at reset and before the next
    defect shall equal the contemporaneous clean signal. (RT28)
  - AC5: If a period falls outside 30 to 1,800 seconds or a numerical fault targets a discrete
    point, then application shall reject it. (RT28)
  - AC6: When noisy faults and a boundary reset use different chunk partitions, their values
    and labels for both defect and reset shall remain identical. (RT28)
  - AC7: When drift, noise and saturation overlap during a process ramp, observed values shall
    equal the saturation limit while private labels preserve every active cause. (RT28)
  - AC8: When reset occurs during overlapping defects and a process ramp, the observed value
    shall return to the current clean ramp with all earlier sensor effects cleared. (RT28)
  - AC9: If simultaneous saturation definitions target one point, then composition shall
    reject them with a diagnostic regardless of input order. (RT28)
- **Verification:** `tests/tssource/domain/test_nonadditive_faults.py` (AC1/2/3/4/5/7/8/9),
  `tests/tssource/application/test_fault_chunks.py` (AC6).

### PBI-005-06 · Deterministic fault scheduling with declared rates and coverage

- **Feature:** F3.
- **Serves:** RT28 (traceable rates and schedule inputs).
- **Size:** M.
- **Depends on:** 05.
- **Context:** Validation needs known faults without rendering a month of values. Random rates
  alone cannot guarantee every kind appears in a fixed finite scenario.
- **What:** A seeded schedule with rates per eligible point-day, durations, parameter bounds,
  applicability and explicit overlap policy. The default 30-day acceptance scenario covers
  all kinds; the mixed-operation profile includes simultaneous process and sensor problems.
- **How:**
  1. Propose `src/tssource/domain/faults/schedule.py` with `FaultSchedule` and allocation rules;
     `src/tssource/application/fault_schedule.py` supplies `BuildFaultSchedule` using the draw
     port. G4 specifies exact versioned rates/bounds; they are synthetic fixture parameters.
  2. Separate configured rates from realised counts. Guarantee coverage with explicit mandatory
     examples recorded separately from rate-driven events; never silently inflate rates.
  3. Allocate with stable point/kind keys and canonical candidate order. Retain a no-overlap
     default for isolated acceptance checks; enable compatible overlap explicitly in the
     mixed-operation profile, with a declared concurrency bound and a targeted bias-plus-drift
     episode with spikes on the same point. Bound rejection and diagnose impossible coverage.
     Reset terminates earlier effects. Exclude discrete points from numerical defects.
  4. Build once for the full scenario and slice for chunks. Keep unrelated points out of each
     other's allocation pools so adding a point cannot move existing scheduled faults.
  5. In the mixed-operation scenario, include a declared shared-driver disturbance affecting
     related equipment while a selected sensor has overlapping defects. Keep independently
     seeded background faults and explicit coupled episodes distinct in schedule evidence;
     no claim is made that configured frequencies were measured from a plant.
- **Out of scope:** Thirty days of emitted values, acquisition and realism claims.
- **Acceptance criteria (EARS):**
  - AC1: When the default five-site plant is scheduled for 30 days with seed 17, its schedule
    shall include all nine kinds without rendering values. (RT28)
  - AC2: When inputs repeat, scheduling shall return identical ordered definitions and counts.
    (RT28)
  - AC3: When an unrelated point is added, existing schedules shall remain identical. (RT28)
  - AC4: When a no-overlap schedule is produced, each point's active defect intervals shall
    be disjoint with every parameter inside its declared bounds. (RT28)
  - AC5: If rates/bounds are invalid or mandatory coverage cannot fit, then scheduling shall
    terminate with a diagnostic naming the unsatisfied kind or constraint. (RT28)
  - AC6: When evidence is requested, scheduling shall separate configured rates, rate-driven
    counts, mandatory-example counts and coupled episodes with units and eligible population.
    (RT28)
  - AC7: When the mixed-operation profile runs, its schedule shall contain an overlapping
    bias/drift/spike episode and simultaneous related-point disturbances within its declared
    concurrency bounds, without incompatible saturation collisions. (RT28)
  - AC8: When overlapping definitions are permuted or sliced across chunk boundaries, composed
    values and labels shall remain identical. (RT28)
- **Verification:** `tests/tssource/domain/test_fault_schedule.py` (AC4/5),
  `tests/tssource/application/test_fault_schedule.py` (AC1/2/3/6/7),
  `tests/tssource/application/test_fault_chunks.py` (AC8).

### PBI-005-07 · Private labels and reproducible validation evidence

- **Feature:** F4.
- **Serves:** RT17 (policy reconciliation), RT28 (traceable fixture inputs).
- **Size:** M.
- **Depends on:** 03, 06.
- **Context:** Later acquisition/quality work needs explanations and repeatable inputs.
  Consumer-facing files must not acquire plant identities or defect answers.
- **What:** Private process/fault labels under `truth/`, retaining `truth/faults.jsonl.gz`;
  a manifest recording plant counts, seed, origin/period/grid, configuration version/digest,
  rates, realised counts, scenario/overlap policy and measurement protocol; repeatable isolated
  and mixed-operation integration fixtures.
- **How:**
  1. Propose `src/tssource/application/signal_evidence.py` with `WriteSignalEvidence` and
     `SignalTruthWriter` port; `infrastructure/signal_truth.py` supplies deterministic gzip
     JSON Lines labels and a JSON manifest. G3 chooses invocation; G4 fixes remaining
     filenames and schemas. No acquisition event IDs are invented.
  2. Follow existing `src/tssource/infrastructure/plant_json.py` staging, private permissions
     and handled errors. Reject symlinks at private destinations and remove failed staging
     files. Do not claim transactional publication across multiple files.
  3. Labels include point ID, kind, UTC interval (or reset action instant), parameters,
     synthetic marker and schema version. Keep labels and clean references private.
  4. Integrate real plant, renderer, scheduler and writer for selected representative points
     over one day. Check full-plant 30-day coverage from its schedule only. Preserve existing
     catalogue bytes and separate observed fixture counts from future projections.
  5. Run mixed fixtures with seeds 17, 29 and 43; retain these seeds before implementation.
     Include operating-mode transitions, delayed related-point responses and simultaneous
     defects, including an effect masked by saturation and a reset during a process change.
     Compare autocorrelation, value/change cross-correlation, response delays, normal-range
     occupancy and defect overlap counts against declared synthetic profile expectations.
     Apply the PRD's 0.3-0.9 check to its reference fixture only. G4 fixes profile-specific
     tolerances before build; never retune them after inspecting generated output.
- **Out of scope:** Consumer event writing, broad leakcheck, lineage, capacity spreadsheet,
  throughput targets and release deployment.
- **Acceptance criteria (EARS):**
  - AC1: When evidence is written, every process event and fault shall have a private label
    containing required fields without invented acquisition event IDs. (RT28)
  - AC2: When the same fixture is written twice, label and manifest bytes shall be identical,
    including compressed output. (RT28)
  - AC3: When evidence is reconciled with the plant, counts/policies/nullable intervals shall
    match without periodic completeness denominators for exception/lab points. (RT17)
  - AC4: When evidence is published beside an existing consumer catalogue, all new
    answer-bearing files shall remain beneath `truth/` with catalogue bytes unchanged. (RT28)
  - AC5: If writing fails or a private destination is a symlink, then the writer shall report
    a handled failure without returning success or leaving staging files. (RT28)
  - AC6: When the integration scenario uses one-hour/six-hour chunks, ordered values and
    private evidence shall match exactly. (RT28)
  - AC7: When the manifest is read, it shall identify inputs needed to repeat the fixture and
    distinguish observed counts from unmeasured projections. (RT28)
  - AC8: When the three fixed-seed mixed fixtures run, each shall satisfy its declared
    profile-specific temporal/relationship checks with labels retained for masked and
    concurrent faults. (RT28)
  - AC9: When a mixed fixture resumes from restored continuation state, its subsequent samples
    and evidence shall match uninterrupted rendering. (RT28)
- **Verification:** `tests/tssource/integration/test_signal_evidence.py` (AC1/2/3/4/6/7/8/9),
  `tests/tssource/test_signal_truth.py` (AC5).
