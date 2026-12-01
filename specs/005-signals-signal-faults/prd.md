# PRD · 005 · Signals and signal faults

> **Phase 1 · Discover**, closed by **G1 · PRD validated** (both of us approve).
> Dossier `specs/005-signals-signal-faults/` · branch `spec/005-signals-signal-faults` · kind **feature** · created 2026-12-01.
> How to fill this file: [lifecycle, phase 1](../../harness/lifecycle.md#phase-1-discover).

## Requirements digest

The technical requirements this work serves, read from `docs/requirements/` (gate G0 checks that
every RT cited here exists):

| RT | Phase | What must hold | How we verify it |
|---|---|---|---|
| RT17 | P | Completeness shall only be computed when the expected frequency or quantity is defined. | Do not apply the same denominator to a periodic tag and to a report-by-exception tag. |
| RT28 | P | Sizing shall declare tags, frequencies, average size, history, concurrency and growth, separating measurement from projection. | A capacity spreadsheet with traceable inputs and a matching test. |

This dossier supplies synthetic fixtures for RT17 and RT28, rather than completing either
platform requirement. Signals retain the plant's periodic, report-by-exception and lab policies;
evaluating a value on a time grid does not declare an expected arrival count. The default plant,
rendered period, grid and fault-rate configuration provide traceable inputs to later sizing.

The full RT01-RT42 catalogue was considered. Related work deliberately left out includes quality
rules and dispositions (RT14), completeness calculation (RT17), published dataset reconstruction
(RT20-RT25), the capacity spreadsheet and full sizing assumptions (RT28), sustained throughput and
publication delay (RT29), industrial-scale proof (RT30), ML datasets (RT33), configuration-change
audit (RT38), and load monitoring (RT39-RT40). Acquisition and the source contracts own delivery
frequency and source metadata. Existing time-core contracts (RT07, RT12) remain intact. RT01 and
RT36 remain constraints: all inputs are fictional, with no plant connection or credentials.

## Problem

The reliability engineer needs to distinguish a real process change from an instrument that
misreports it. Independent random values cannot show whether a quality rule mistakes a trip or
a setpoint response for a sensor defect. Unlabelled anomalies cannot establish what the rule
missed or falsely flagged. There is no real plant available for these experiments.

The merged plant and catalogue describe equipment, related points, ranges and sampling policies.
The benchmark produces random-walk load, but the plant has no renderer for related process
signals or labelled sensor faults. This leaves later acquisition and quality experiments without
repeatable values or known explanations for their changes. No business time or monetary saving
has been measured for this slice.

## Goals and success metrics

The baseline is current main, with dossier 004 released and the time-core corrections merged.
Targets below inherit original roadmap cards 09 and 10 unless marked as proposals.

| Goal | Metric | Baseline today | Target | How we measure |
|---|---|---|---|---|
| Supply process-like values | Range, response and related-signal checks | Plant metadata and independent benchmark load only | Clean values stay in each instrument's declared range. A noise-free setpoint response is within 5% of the commanded change after five declared time constants. The default loop PV/controller-output correlation is between 0.3 and 0.9 over a declared one-day fixture; related changes have positive correlation below 1. | Render fixed-seed fixtures, check ranges, compare the response with its declared operating points and time constant, and calculate both value and change correlations. |
| Reproduce results across chunks | Ordered values, process labels and fault schedules | No plant-derived renderer or fault scheduler | Identical seed, plant, configuration, grid and period produce identical results in one-hour and six-hour chunks. Adding an unrelated point leaves existing points unchanged. Different seeds change a declared noisy fixture. | Compare ordered values and labels across chunk sizes, reruns, and a fixture with an extra unrelated point. |
| Separate process events from sensor defects | Behaviour and fault coverage, labels and exact effects | No process-event or sensor-fault truth | Cover all in-scope behaviour families and all nine sensor-fault kinds. Every process event and fault has a private label with type, point, UTC interval and parameters. The default 30-day schedule includes each fault kind at least once. | Inspect small deterministic fixtures and the default-plant schedule without materialising 30 days of values. Check spike locations, saturation equality, drift within 1% of its declared accumulated offset, and reset to the clean signal. |
| Preserve sampling and sizing context | Policy metadata and declared fixture inputs | Dossier 004 declares scan classes and nullable intervals | Preserve every point's policy and nullable expected interval. Record plant counts, seed, period, grid, configuration version and declared fault rates with the validation evidence. Evaluating an exception or lab point creates no periodic completeness denominator. | Reconcile a generated fixture with the plant inventory and compare periodic, exception and lab examples. Separate observed fixture counts from future storage and throughput projections. |

## Users and scenarios

- **Reliability engineer.** Compares a legitimate process trip, a campaign change and a sensor
  defect using private labels. Later quality-rule work can measure which cases it confuses.
- **Acquisition implementer.** Requests seeded values for existing plant points over an explicit
  UTC grid and receives the same values when processing the period in different chunks. The
  later acquisition layer decides which values become externally visible events.
- **Model evaluator.** Examines correlations between related points while retaining independent
  noise and keeping plant identities, clean references and defect labels out of consumer data.

## Scope

### In scope

- Plant-derived signal profiles in engineering units, using the existing instrument ranges,
  equipment relationships, shared area drivers and point data types.
- Stationary mean-reverting behaviour, first-order setpoint responses, campaign shifts and
  ramps, trips and restarts, slow process degradation, daily and weekly patterns, and digital
  or mode states. These are legitimate process behaviours, with separate private event labels.
- Parameterised relationships between points that share a driver, with independent variation
  so related signals are not copies. State carries across time chunks without changing results.
- Nine sensor-fault kinds: extra noise, spikes, drift, bias, steps, trends, saturation,
  oscillation and calibration reset. Oscillation periods range from 30 seconds to 30 minutes.
- A deterministic schedule with explicit rates, parameter bounds and overlap policy. The
  proposed default forbids overlapping faults on one point. Any supported override declares
  precedence and retains labels for both faults; it must not depend on arrival order.
- Private process and fault labels beneath `truth/`, including point identity, kind, UTC
  interval and parameters. Fault labels retain the planned `truth/faults.jsonl.gz` destination.
  Event IDs are attached only when the later lineage work creates acquisition events.
- Executable validation of the renderer and schedule, with fixture inputs sufficient to repeat
  each result. The interface approach and exact contracts are reviewed at G3 and G4.

### Out of scope

- Physics simulation, calibration against an operating plant, or claims of industrial realism.
- Acquisition pacing, real-time/backfill orchestration, exception filtering, historian
  compression, laboratory sample/result timing, clock faults, outages, replay or late delivery.
- Consumer event-file publication, event IDs and lineage, configuration-change audit, and the
  broader answer-key leak guard. Private labels must still remain separate from consumer files.
- Quality-rule implementation, completeness scoring, model training or evaluation scores.
- Throughput targets, a capacity spreadsheet, storage estimates or profiles beyond the default
  five-site plant. Full-scale 30-day value generation belongs to later acquisition and trials.

## Constraints and assumptions

- Inherit the approved roadmap split: original cards 09 and 10 at commit `42547d0`, following
  the released [plant and tag catalogue](../004-plant-tag-catalogue/release.md). The default
  plant has five sites and approximately 2,050 instrumented points. Counts are measured from
  the actual fixture rather than treated as an industrial inventory.
- Use Poetry, Python and the existing Docker Compose runtime. Keep domain and application
  independent of numerical and file libraries; numerical adapters and their contracts are
  decided at G4. Historical card suggestions are context, not approved implementation design.
- Inputs use explicit UTC-aware times and declared grids. No signal or fault calculation reads
  the wall clock. Random streams must be stable for each point and purpose; the inherited
  seed-stream approach remains subject to the implementation specification.
- Proposed interpretation: clean process values respect engineering ranges. Sensor defects may
  exceed them, preserving evidence of outliers instead of silently clipping every fault.
- Proposed interpretation: transient and fault intervals use start-inclusive, end-exclusive
  bounds; persistent bias or step effects continue to the declared end or a reset. A reset
  restores the clean signal. Detailed composition rules are resolved before G4.
- Proposed interpretation: the historical 5% response threshold applies to the deterministic
  response, with noise assessed separately. The stationary mean tolerance and exact correlation
  fixture need agreement before their backlog criteria are approved at G2.
- A lab point may expose a value for evaluation, but that does not schedule laboratory results.
  The catalogue currently makes setpoint-fraction points periodic. Preserve that policy unless
  a separately reviewed catalogue change is authorised; do not silently reclassify them.
- Build one approved card per feature branch after G4. Keep the execution specification within
  50 lines; split the dossier if its scope cannot be specified clearly within that limit.

## Risks and open questions

Likelihoods are qualitative planning judgments, not measured production frequencies.

| Risk or question | Impact | Mitigation or owner |
|---|---|---|
| Process behaviour looks physically plausible without being validated (medium likelihood) | Consumers may infer real equipment behaviour | Mentor confirms the synthetic-only claim and the minimum behaviour coverage. No plant accuracy claim is made. |
| Chunk boundaries or new points shift random draws (high implementation risk) | Repeated experiments change without a scenario change | Mentee checks stable per-point streams, boundary events and one-hour/six-hour equality before build completion. |
| Clean ranges conflict with out-of-range fault evidence (medium likelihood) | Clipping hides defects or changes the expected spike effect | Mentor chooses whether the proposed clean-only range constraint is appropriate at G1. |
| Noisy response and correlation targets lack a fully declared fixture (high until refined) | Tests become flaky or can pass a cherry-picked example | Mentor agrees the intended meaning at G1; mentee proposes a fixed measurement protocol and tolerances for G2. |
| Historical setpoint wording differs from the released periodic catalogue (confirmed) | Silent policy changes break sampling and sizing expectations | Mentor reviews preserving current policies now and assigning any reclassification to a separate change. |
| Fault scheduling coverage is confused with emitting 30 days of values (medium likelihood) | Discovery accidentally commits to acquisition and capacity work | Mentee proves coverage from the schedule; later acquisition supplies emitted-event evidence. |
| Fault overlaps, reset semantics or labels leak the answer (medium likelihood) | Defect effects become ambiguous or evaluation becomes invalid | Mentor reviews no-overlap defaults and the private-label boundary; precise precedence and publication contracts are settled by G4. |

## Review notes (optional)

_Nothing needed to approve. The approval itself records who approved which exact text and when.
Add a line here (or use `--note` when approving) only for a decision worth remembering, such as
a risk we accept or a change we asked for._
