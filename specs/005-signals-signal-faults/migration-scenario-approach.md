# Historical combined YAML scenario approach

This preserves the earlier combined-scope approach and its literature notes as input for
the future scenario dossier. It is not the current 005 interface or authority to build.
See the current PRD, backlog and ux-approach.md.

# Approach · 005 · Signals and signal faults

> **Phase 3 · Structure**, closed by **G3 · Approach approved** (both of us approve).
> In a data platform the "user experience" is often an API, a command line, a dataset or a
> dashboard: *how a person or a system meets what we build*. How to fill this file:
> [lifecycle, phase 3](../../harness/lifecycle.md#phase-3-structure).

## Is a prototype needed?

No. The acquisition implementer consumes an in-memory operation; the reliability engineer
uses a bounded validation command and reads private evidence files. Existing `plant build`
and `catalog build` establish the local output/error conventions. A concrete walkthrough
is sufficient to review this interaction; the numerical behaviour needs tests rather than a
mock screen. No prototype code is created at G3.

## Interface approach

This approach serves [backlog](backlog.md) cards 01-06 through callable operations and selects
the human invocation left open in card 07. [ADR-0032](../../docs/architecture/decisions/0032-expose-signal-validation-through-a-bounded-local-command.md)
records the proposal. Exact signatures, schemas, defaults and CLI validation tests are settled
at G4; the examples below describe the intended interface and do not run yet.

| User | Entry point | Interaction and result |
|---|---|---|
| Acquisition implementer | In-memory rendering and scheduling operations | Pass a plant, selected point IDs, explicit UTC origin/period/grid, seed and versioned scenario. Receive ordered samples, continuation state and separately accessible private labels. |
| Reliability engineer | `poetry run tssource signals validate` | Supply a versioned YAML scenario, optional explicit seed override, chunk size and output directory; inspect evidence in importance order. |
| Model evaluator | Private evidence files | Inspect process/fault labels and manifest to explain a change, masked defect or reset. Keep all answer-bearing evidence with the evaluator. |

### Human workflow

The proposed command is a local, bounded validation entry point. It runs a versioned one-day
fixture over representative plant points and separately constructs a 30-day full-plant fault
schedule to check coverage. It does not render a month of values. The fixture configuration
declares its UTC origin, bounds, grid, points, equipment profiles and statistical tolerances;
the manifest records them. Scenarios are authored as YAML and reviewed in version control.
G4 freezes the initial schema and bounded execution limits before implementation. The initial
examples are acceptance and mixed-operation files, not hard-coded names in the runner.

```bash
poetry run tssource signals validate --scenario scenarios/signals/mixed-operation.yaml --chunk-hours 1 --out data/ts_source/signals-mixed-17-1h
poetry run tssource signals validate --scenario scenarios/signals/mixed-operation.yaml --chunk-hours 6 --out data/ts_source/signals-mixed-17-6h
poetry run tssource signals validate --scenario scenarios/signals/acceptance.yaml --chunk-hours 1 --out data/ts_source/signals-acceptance-17
```

- `acceptance.yaml` isolates mathematical effects and retains the no-overlap policy.
- `mixed-operation.yaml` uses equipment-specific operating profiles, delayed related-point
  responses, mode changes and compatible simultaneous sensor defects. It retains labels
  even when saturation hides drift or noise. Reset clears sensor effects while the current
  process continues. The YAML selects its overlap policy explicitly.
- The engineer repeats mixed-operation with seeds 17, 29 and 43 for the approved validation
  protocol. The implementation must not search for a passing seed or retune tolerances.
- The scenario declares its seed. An optional explicit `--seed` override supports the fixed
  17/29/43 validation protocol; evidence records the override and effective seed. Scenario
  content, not `TSSOURCE_SEED`, supplies the default. Output follows `--out` or the existing
  `TSSOURCE_OUT` setting. Each comparison uses a different directory; assume one writer per
  directory. Chunk size is an execution choice, not a scenario parameter.
- On success, stdout reports scenario/seed, rendered point/sample counts, checks passed and
  paths to the private evidence. Usage errors return 2; handled failures, including failed
  fixture checks, return 1 with a short explanation on stderr; success returns 0. The
  benchmark-only throughput code 3 does not apply.
- A failed check names the check, affected point or relationship, expected criterion and
  observed value, with its importance score and reason. The command never reports a partial
  result as success. After interruption
  or a failed write, rerun into a fresh directory and wait for exit 0 before using evidence;
  existing files do not by themselves indicate a completed validation.

The CLI implements card 07's bounded evidence operation through the existing composition root;
cards 01-06 remain callable without a CLI or filesystem. It reads declarative scenarios using
the approved process/fault vocabulary; scripts, arbitrary expressions and plugin imports are
outside the initial language. Actual YAML files and loader code are created only after G4.

### Scenario-as-code: a concept to develop

Here, **scenario-as-code** means a version-controlled, machine-checkable declaration of the
conditions, actors, temporal behaviours, faults and expected observations of an experiment.
The term is a working project concept, not a claim that a universal framework or established
YAML schema exists. YAML is the initial authoring format; the model's meaning, execution rules,
validation and evidence make it more than a bag of settings.

A targeted literature search on 2026-12-01 found useful adjacent work. It did not establish an
authoritative cross-domain framework under this exact name; that is a search finding, not proof
that no prior use exists.

| Reference | What it establishes | Proposed lesson for Orion |
|---|---|---|
| [Fremont et al., Scenic: A Language for Scenario Specification and Data Generation](https://arxiv.org/abs/2010.06580) | A probabilistic language describes distributions of scenes and dynamic behaviours subject to constraints | Distinguish a reusable scenario from a concrete seeded realisation; specify constraints explicitly |
| [ASAM OpenSCENARIO DSL language introduction](https://openscenario.asam.net/ASAM_OpenSCENARIO_DSL/current_dsl_v2.x/language-reference/introduction.html) | Declarative scenarios support variation, temporal composition and monitoring | Give concurrent process events/faults explicit semantics and measure coverage rather than counting files |
| [Chaos Toolkit experiment specification](https://chaostoolkit.org/reference/api/experiment/) | Experiments describe hypotheses, actions and probes; YAML can represent its JSON-defined model | Keep expected observations and measurable checks alongside stimuli, with separate execution evidence |

These are design influences, not adopted dependencies or compatibility claims. Scenic and ASAM
focus on different simulation domains; Chaos Toolkit can operate on real systems, whereas Orion
005 remains an offline fictional-plant generator. The proposed first slice is:

| Element | Meaning in Orion 005 |
|---|---|
| Scenario definition | Schema version, stable scenario ID, purpose, plant/profile references, UTC windows/grid, point selectors, seed, process events, fault rates/episodes, overlap rules and named checks |
| Validated execution plan | Immutable resolved values: known points, units, event instants, compatible overlaps, parameters and mandatory validation checks; independent of YAML syntax |
| Realisation | Concrete seeded schedules and generated values under pinned implementation/profile versions |
| Evidence | Expected versus observed checks, complete private labels, source/effective configuration fingerprints and reproduction inputs |

Proposed lifecycle: author YAML, review its diff, validate structure and domain semantics,
resolve an immutable plan, execute with an explicit seed, inspect evidence, and revise through
a reviewed version. Changing a scenario creates a different experiment; changing chunk size
must not change its logical history. Language version and scenario revision are separate.

Initial YAML files may vary approved parameters and event timelines, rather than being mere
aliases for built-in fixtures. They cannot introduce new behaviour implementations. The
mandatory dossier checks cannot be removed or weakened by a scenario to obtain success;
additional exploratory checks are recorded separately. G4 defines exact keys, units, value
bounds, duplicate/unknown-field rejection, resource limits and source/effective digests. The
loader belongs in infrastructure and maps data into typed values; loading a file never runs
user-provided code. Existing PyYAML is already declared in `pyproject.toml`.

No runtime schema is frozen at G3. The proposed `scenarios/signals/` location and these authoring
examples are documentation only until G4. General nested scenario imports, a constraint solver,
custom expressions, automatic parameter search and a standalone reusable framework remain
research directions. Evaluate them from concrete needs rather than add them to this dossier.
If exploration needs behaviour beyond the approved PRD/backlog, propose that scope explicitly.

### Inspection order and importance score

The following proposed scores express review priority on a 0-100 ordinal scale. They are
transparent project policy, not calibrated probabilities, fault magnitudes or plant risk.

| Score | Inspect first | Reason |
|---|---|---|
| 100 | Invalid scenario, inconsistent identity/time, missing reproduction inputs, incomplete/corrupt evidence | The result cannot be trusted or repeated |
| 90 | Failed mandatory numerical, continuity, correlation or coverage checks | The generated experiment violates its declared contract |
| 70 | Process/fault timeline, concurrent causes, saturation masking and reset effects | Explain observed changes after establishing valid evidence |
| 40 | Complete reproduction details and passed-check context | Support investigation and comparison once urgent findings are understood |

Sort by descending score, then failed status before informational status, then stable check/event
ID and point ID. Every entry shows score, category, reason, affected point/interval where
available, expected/observed result where applicable, and the private evidence location.
All mandatory failures remain visible and fail the command regardless of score. A valid
intentionally injected fault is information, not a failed generator check. Missing provenance
scores 100; complete provenance displayed for reference scores 40. Do not combine findings
into an opaque average or let a low score hide a required check. G4 specifies the complete
category mapping and tests tie ordering; the summary previews the highest-priority entries
while private evidence retains all findings.

### Evidence and audience

| Surface | Contents | Audience |
|---|---|---|
| In-memory samples | Point ID, UTC instant, value and unchanged sampling metadata | Trusted generator/acquisition code; internal IDs are not a consumer export contract |
| Continuation state | Process history needed for delays, random streams and active defects | Trusted generator caller |
| `truth/faults.jsonl.gz` | All fault/action labels with identities, intervals/instants and parameters | Evaluator only |
| Private process labels beneath `truth/` | Legitimate process events with identities and parameters | Evaluator only |
| Private manifest beneath `truth/` | YAML schema/scenario revision, source/effective configuration fingerprints, effective seed, resolved inputs, overlap policy, observed counts and ranked findings | Evaluator only |

G4 finalises the other private filenames and schemas. All evidence carries schema/version and
synthetic markers. No new answer-bearing file is written outside `truth/`, and the command
preserves any existing consumer catalogue bytes. Values and private truth are separate result
projections; samples may carry defects without exposing their explanations. This is a local
evaluation boundary, not an access-control service or the later broad leak guard.

### Continuation and recovery

One six-hour render and six consecutive one-hour renders describe the same history. A caller
passes the returned state to the next call; it does not restart noise, process dynamics or
fault elapsed time at each boundary. Restoring the same saved native state in a new renderer
must produce identical subsequent samples. To reconstruct an arbitrary interval, a later
caller can replay from origin or restore an earlier state. Durable checkpoint files and a
resume CLI belong to acquisition, so they are not introduced here.

```mermaid
sequenceDiagram
    actor Engineer as Reliability engineer
    participant Entry as Local validation command
    participant Render as In-memory scenario operations
    participant Truth as Private evidence
    Engineer->>Entry: Supply YAML scenario and output directory
    Entry->>Entry: Validate and resolve scenario before generation
    Entry->>Render: Render one-day selected points in consecutive chunks
    Render-->>Entry: Values, continuation state and separate labels
    Entry->>Render: Build full-plant 30-day schedule only
    Render-->>Entry: Coverage, simultaneous causes and schedule inputs
    Entry->>Truth: Write private labels and reproduction manifest
    Entry-->>Engineer: Findings by importance, evidence paths and status
    Engineer->>Truth: Explain ramp plus drift, spikes and saturation
```

The renderer owns continuity; the validation operation owns the fixed measurement protocol.
The evaluator uses private evidence to see effects that the observed series alone can hide.
Participants denote roles and operations, not third-party tools.

## Prototype (optional)

Not applicable. The command examples, audience table and walkthrough are the review artifact.

## How we validate the approach

Walk through these scenarios in the G3 review, then execute them after G4 during build and
validation. This document is an interface proposal, not evidence of implemented behaviour.

1. Select mixed-operation.yaml with its declared seed 17 and a fresh directory. Identify the
   YAML's revision/fingerprints in evidence, its resolved origin/grid, and the distinction
   between the one-day rendered subset and 30-day schedule coverage.
2. Inspect a process ramp with concurrent bias, drift and spikes followed by saturation.
   Locate every cause in private labels, including masked causes. At reset, verify that the
   observed series returns to the current ramp rather than its value before the ramp.
3. Repeat with one-hour and six-hour chunks into separate directories. Compare ordered values
   and logical evidence. The manifest records logical fixture inputs, not the execution
   partition, destination path, elapsed wall time or execution timestamp; these would break
   the backlog's byte-reproducible evidence contract. Chunk-size verification is separate
   test execution evidence, not part of the deterministic manifest.
4. Repeat mixed-operation with seeds 29 and 43. Expect changed noisy values and seeded fault
   schedules while retaining profile-specific constraints and labelled coupled examples.
5. Pass returned state through a simulated renderer restart. Verify uninterrupted-equivalent
   values without promising a durable checkpoint or resume command.
6. Request a missing/malformed YAML file, unknown key or invalid chunk size; expect usage exit 2
   before generation. Simulate a failed
   numerical check or private write; expect exit 1 and an actionable error. Do not treat any
   files left after failure as successful evidence.
7. Place an existing consumer catalogue beside the destination. Verify it remains byte-for-byte
   unchanged and that private labels are kept from the downstream consumer.
8. Compare score-100 missing provenance, score-90 failed response checks, score-70 concurrent
   fault explanations and score-40 complete reproduction details. Verify descending order,
   visible reasons and a failure exit whenever a mandatory check fails, independent of score.
9. Change a supported event offset in a copied YAML file. Expect a distinct effective scenario
   fingerprint and a corresponding changed timeline; replay the unmodified file and expect
   identical evidence. Verify that an omitted mandatory check does not disable validation.

The agreed direction is a small Orion-specific scenario-as-code model authored in YAML, with
transparent importance-ranked evidence and fresh-directory reruns after interruption. We are
exploring its usefulness through the two initial fixtures rather than declaring a general
framework complete. A dashboard, visual scenario editor or full event-file generator would
require additional scope. The command/schema details remain
inexpensive to revise before G4; changing state semantics after build would affect all cards.
