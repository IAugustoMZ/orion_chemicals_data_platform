# Execution specification · 005 · Portable process time series with optional AVEVA

> G4 approves this file, plan.md and tasks.md together. All decisions below are proposals
> until both reviewers approve at their terminals. G1-G3 passed before this draft.
> Six cards deliver one source boundary; AVEVA success remains the primary feasibility goal.

G4 chat review selected the simple heated-vessel/feed/pump reference process, the documented
AVEVA setpoints applied at seconds 60/120, and retention of owned failed-attempt artifacts
for diagnosis. These choices are reflected below and await content-bound terminal approvals.

## Context collected

| Source | Where | Contribution |
|---|---|---|
| Requirements catalogue | [RT catalogue](../../docs/requirements/rt-catalog.yaml) | RT02 source contract; RT17 policy distinction; RT28 measured fixture inputs |
| Product scope | [PRD](prd.md) | Portable default, optional physical source, exact replay and no hidden failover |
| Work allocation | [Backlog](backlog.md) | Six cards and ACs; focused smoke groups |
| Human workflow | [Approach](ux-approach.md) | Existing CLI, explicit owned-copy probe, honest end-of-history |
| Architecture rules | [Principles](../../harness/principles.md) | Pure domain, native values, small Protocol ports and bootstrap wiring |
| Baseline security | [Security](../../harness/security.md) | Validated inputs, fictional authoring, private truth and no credentials |
| Documentation rules | [Upkeep](../../harness/architecture-upkeep.md) | Same-card ADRs, diagrams, READMEs and teaching guide |
| Existing implementation | `src/tssource/{bootstrap.py,application/plant.py,domain/plant/model.py,infrastructure/plant_json.py,interfaces/cli/app.py}` | Layering, metadata, error and publication precedents |
| Local SDK and models | [Research](aveva-research.md) | APS/SDK 10.0.1; structural Query, stepping and snapshots; model initialization |
| Runtime reference | [Python.NET documentation](https://pythonnet.github.io/pythonnet/python.html), consulted 2026-12-01 | Select netfx before importing clr |
| Dependency metadata | [Python.NET 3.0.5](https://pypi.org/project/pythonnet/3.0.5/), consulted 2026-12-01 | Candidate pin compatible with the installed Python 3.11 interpreter |
| Prior decisions | ADR-0033, ADR-0035 through ADR-0037 | Dossier boundaries, backends, invocation and complete concise contracts |

## Behaviour

Each row is an EARS behaviour group for one card. The referenced ACs remain independently
required; the following contracts define their executable meaning.

| ID | Behaviour | RT | Backlog ACs |
|---|---|---|---|
| SPEC-005-B01 | When a source request arrives, the system shall validate its selected backend, time, identities, policy and capabilities before side effects. | RT02, RT17, RT28 | PBI-005-01 AC1-AC7 |
| SPEC-005-B02 | When the explicit physical probe runs, the system shall report verified capabilities and owned-copy step/restore observations, or a bounded diagnostic with attempted remedies. | RT02, RT28 | PBI-005-02 AC1-AC6 |
| SPEC-005-B03 | When synthetic generation runs, the system shall produce the declared seeded reference process with exact chunk/restore equality and separate labels. | RT02, RT17, RT28 | PBI-005-03 AC1-AC8 |
| SPEC-005-B04 | When an accepted capture is written or replayed, the system shall preserve verified logical content, provenance and actual available history. | RT02, RT17, RT28 | PBI-005-04 AC1-AC8 |
| SPEC-005-B05 | When the prepared physical pilot runs, the system shall capture confirmed coherent solved-time samples and overlapping inputs with separately measured repeatability. | RT02, RT17, RT28 | PBI-005-05 AC1-AC7 |
| SPEC-005-B06 | When a user invokes a source operation, the system shall expose its actual source/outcome without vendor dependencies in portable paths or automatic fallback. | RT02, RT17, RT28 | PBI-005-06 AC1-AC6 |

## Architecture impact

Before: commands build inventory/catalogue or run independent benchmark load; no process source exists.

```mermaid
flowchart LR
    C["Existing commands"] --> B["Composition root"]
    B --> P["Plant and catalogue use cases"]
    P --> I["Inventory and naming domain"]
    B --> L["Benchmark load use case"]
```

After: commands select one source operation; portable consumption remains independent of the external solver.

```mermaid
flowchart LR
    C["Source commands"] --> B["Composition root"]
    B --> U["Source operations and small ports"]
    U --> D["Pure contracts and reference dynamics"]
    S["Seeded draw adapter"] -.-> U
    A["<img src='https://cdn.simpleicons.org/python/3776AB' width='28' height='28'/><br/>Python SDK adapter"] -.-> U
    A --> V["<img src='https://www.aveva.com/content/dam/aveva/images/logos/aveva/header-logo.svg' width='64' height='28'/><br/>AVEVA<br/>external Windows solver"]
    F["Private capture adapter"] -.-> U
    F --> T["Verified capture and separate labels"]
    R["Read-only replay adapter"] -.-> U
    R --> T
```

Solid arrows denote calls or data access; dotted arrows denote port implementations. Only the
explicit physical path loads the SDK. The solver stays outside the platform containers.

| Component | Change | Layer | Purpose |
|---|---|---|---|
| Process source model and reference dynamics | Added | Domain | Source contracts and pure numerical rules |
| Selection/probe/generate/capture/replay/run operations | Added | Application | Orchestrate native values through small ports |
| Counter draws, private store and optional vendor session | Added | Infrastructure | External randomness, files and SDK |
| Source group and factories | Changed | Interfaces/bootstrap | Translate input and wire exactly one selected path |
| Existing plant, catalogue and time core | Preserved | Existing layers | No identity/policy reclassification or catalogue-byte change |
| Harness and approval mechanism | Preserved | Governance | No skip/approval/progress bypass |

| Dependency | Choice | Group | Contract |
|---|---|---|---|
| Standard library | Existing supported Python 3.11-3.13 | Runtime | Synthetic dynamics/draws, JSON, hashing and XML inspection |
| Python.NET | `pythonnet==3.0.5`, Windows platform marker | New optional `aveva` group | Initial physical proof targets 64-bit Python 3.11.9 and explicit netfx; lock transitive versions |
| simcentralconnect | Vendor SDK 10.0.1 under an explicit local SDK root | External licensed asset | Load the local package only for AVEVA; never declare a nonexistent public PyPI dependency or commit its files |
| Vendor assemblies/models | Matching installed APS 10.0.1 | External licensed asset | Record hashes/builds; no proprietary assets in Git or container images |

## Contracts and data

### Shared request and result

| Value | Fields or rule | Version |
|---|---|---|
| `BackendKind` | `synthetic`, `aveva`, `replay`; omitted generation backend resolves to synthetic | 1 |
| `SourceContract` | owner=`orion-simulation-lab`; source ID; interface version; point fields; UTC/raw time basis; limits; policies; available history | 1 |
| `SourcePoint` | stable ID, source variable/role, equipment, unit, data type, engineering range when known, scan class, nullable expected interval | 1 |
| `SourceRequest` | backend, UTC experiment origin, aligned half-open interval, grid, ordered unique point IDs, backend-specific typed inputs | 1 |
| `CleanSample` | point ID, UTC instant, raw elapsed value/unit, native float/bool/int, canonical unit, type, policy/expected interval and validity | 1 |
| `ProcessLabel` | stable ID, affected points, kind, half-open interval, parameters, requested/confirmed simulated application times | 1 |
| `SourceProvenance` | requested/effective backend, original generation backend, profile/model/mapping/baseline identities and hashes, runtime/generator versions, effective seed when relevant | 1 |
| `SourceResult` | actual samples, separate labels, requested/actual bounds, evaluated counts, completion status, provenance and backend-specific continuation | 1 |
| State capability | Synthetic has native immutable state; replay has a capture-bound cursor; AVEVA has an owned session/baseline handle, not portable solver serialization | 1 |
| Failure | Typed `TssourceError` subclass with operation/category, known state and corrective action; no stack trace or secret in CLI output | 1 |

Point IDs are source-scoped: `synthetic:reference-v1:<channel>` or the verified physical
model namespace plus variable path. Replay preserves those identities. Event IDs derive
from profile/fixture event ID, affected points, origin, parameters and logical timing;
exclude seed, chunking, output path and owned-session UUID so fixed timelines retain labels.

UTC strings serialize with six fractional digits and `Z`. Internal positions use integer
microseconds. Preserve the solver's original elapsed value/unit; derive its UTC clock origin
from the verified baseline so experiment origin corresponds to the first sample. Reject
naive/non-UTC requests, nonfinite values, duplicate/unknown points and invalid units/types.
A valid bool is not accepted as a numeric value merely because Python subclasses int.
Logical experiment bounds and the current execution slice are distinct request fields.
Continuation binds to logical source/configuration/grid bounds, excluding chunk size and
read-selection order. Labels identify logical events once, even across multiple slices.

| Limit | Initial contract |
|---|---|
| Selected points | 1-32; default reference set has 10 |
| Synthetic grid | Exactly one second for reference-v1; other grids explicitly unsupported |
| Physical pilot | Exactly one-second output spacing, one hour, reviewed ten-channel mapping |
| Request bounds | Positive duration at most 604,800 seconds; at most 2,000,000 evaluated point samples |
| Buffers | At most 3,600 instants per processing batch; stream capture/replay beyond that |
| Files | Source model at most 20 MiB; JSON metadata at most 2 MiB; JSONL row at most 16 KiB; capture at most 512 MiB |
| SDK work | One owned execution; default call deadline 30 s, initialization 180 s, whole probe 600 s and whole pilot 1,800 s |
| Time confirmation | Actual output-grid time within 1 microsecond; reject duplicates, reversal or unconfirmed advances |

### Synthetic reference-v1

A declared heated-vessel/feed/pump approximation supplies ten meaningful channels in an
explicit `synthetic:reference-v1` namespace. It does not claim mass/energy-balance physics or
reuse unrelated plant IDs. Preserve existing mapped policies if an explicit plant binding is
provided; otherwise use the profile's declared policies below.

| Channel | Role / unit | Engineering range | Centre | Shared-driver gain | Target change for +10 flow SP | Response tau / delay (s) | Independent stationary noise SD | Policy |
|---|---|---|---|---|---|---|---|---|
| flow.pv | Feed measurement / m3/h | 0-200 | 80 | 10 | 10 | 10 / 0 | 0.30 | periodic_1s |
| flow.sp | Controller setpoint / m3/h | 0-200 | 80 | 0 | 10 | immediate / 0 | 0 | periodic_1s |
| flow.out | Controller output / % | 0-100 | 40 | 2 | 5 | 5 / 0 | 0.10 | periodic_5s |
| pump.pressure | Discharge measurement / kPa | 0-1500 | 600 | 30 | 25 | 15 / 2 | 1.00 | periodic_5s |
| vessel.level | Level measurement / % | 0-100 | 55 | 3 | 2 | 90 / 5 | 0.05 | periodic_5s |
| vessel.temperature | Temperature measurement / degC | 0-200 | 80 | -2 | -1 | 120 / 20 | 0.10 | periodic_30s |
| vessel.pressure | Pressure measurement / kPa | 0-1000 | 250 | 10 | 3 | 30 / 5 | 0.50 | periodic_60s |
| analyzer.concentration | Ideal analyzer / % | 0-100 | 50 | 1 | 0.5 | 60 / 10 | 0.01 | lab, interval null |
| pump.mode | Declared operating mode / 1 | integers 0-2 | 1 | n/a | n/a | constant running mode | 0 | report_by_exception, interval null |
| vessel.alarm | High-level alarm / 1 | bool | false | n/a | n/a | true exactly when observed clean level >85% | 0 | report_by_exception, interval null |

| Rule | Formula / semantics |
|---|---|
| Shared driver | Zero-mean OU recurrence with tau=60 s and stationary SD=0.1; add a +1 shared-input step on [900,2700) seconds |
| Setpoint intervention | +10 m3/h on [1800,3600); retain both overlapping input labels; truncate intervals to requested experiment history |
| Target | Centre + shared gain × delayed shared input + table target change × delayed setpoint-step fraction |
| Response | Exact exponential first-order update over each preceding constant-input grid interval; initialize at the declared centre |
| Independent variation | Per-channel zero-mean OU recurrence, tau=20 s and stationary SD from table; independent of the driver and other points |
| Clean output | Response + independent variation, clipped only to the synthetic engineering range; SP/discrete channels obey their explicit rules |
| Draw contract | Infrastructure SHA-256 counter draws keyed by schema/profile/root seed/stable point-or-driver ID/purpose/absolute grid index; Box-Muller normal mapping; no process-randomized hash or mutable shared RNG |
| Continuation | Store last index, response/noise/driver values and delayed-input history as native immutable values; bind state to request/profile hashes |
| Equality | Exact in the pinned supported environment; compute hidden shared dependencies even if callers omit their output channels |

Draw namespaces use the stable profile ID/version and point/driver identity, not a digest of
the whole requested point collection. Adding an unrelated point must not reseed existing ones.

Noiseless response checks use the analytic exponential and the PRD's 5%-of-command threshold
after five taus. Gain/delay checkpoints use 1e-9 of engineering span. Seeds 17/29/43 remain
fixed. Never retune those seeds, constants or checks after observing generated acceptance data.

### AVEVA probe and physical pilot

| Stage | Frozen operation / acceptance |
|---|---|
| Runtime | Load the explicit trusted SDK root's local simcentralconnect package, choose netfx before clr, and load matching installed assemblies; portable startup performs none of this |
| Owned copy | Inspect XML with DTD/entities rejected, retain input hash, clone locally and replace only the top-level simulation name with a unique `orion-` run name before import; reject collision before mutation |
| Candidate | Prefer installed G2 Deethanizer Detailed Engineering; C1 Detailed Engineering is the documented alternative if the G2 proof fails for a recorded model-specific reason |
| Initialization | Revert `Pro 1` on the owned copy; solve Process, switch/solve FluidFlow, switch Dynamics; inspect actual status after each operation |
| Baseline | At a confirmed idle solved dynamic state, create a new snapshot with history named `orion-initial`, verify restoration twice, and record time/selected values/state limits |
| Bindings | Query model/variable metadata (`name`, `vartype`, `uom`, description); validate variable existence/specification; freeze returned native unit/type in private `bindings.json` |
| Physical sampling policies | Preserve a reviewed plant binding's policies; for the separate ideal-measurement namespace explicitly declare periodic_1s capture channels, not guessed industrial instrument arrival rates |
| Preferred ten channels | `FC1.PV`, `FC1.SP`, `FC1.OP`, `TC2.PV`, `TC2.SP`, `TC2.OP`, `PC1.PV`, `PC1.OP`, `LC1.PV`, `LC2.PV`; metadata must confirm roles/units; no guessed replacements |
| Missing candidate field | Produce an actionable capability report; a reviewed discovered ten-channel binding may replace unavailable candidates before pilot execution, with actual mapping fingerprint retained |
| Prepared input | Export only the owned dynamic copy to private `prepared.simx`, with baseline/mapping/model/library hashes and runtime identity in `prepared.json`; no redistributable model in Git |
| Step/read | Set/verify one-second dynamic dt through documented parameter metadata; `RunSingleStep`, await solved/idle status, read time before and after a batched variable read; require a coherent unchanged instant |
| Labels and sample order | At each grid boundary confirm the prior advance, apply due inputs once, confirm application time, then collect the solved sample; time 0 is the verified baseline; emit [0,3600) |
| Input A | At experiment second 60 set `FC1.SP` to 15000 kg/h, retaining that setting to pilot end |
| Input B | At second 120 set `TC2.SP` to 120 C, retaining it to pilot end; record [120,3600) alongside A's [60,3600) |
| Physical values | Preserve finite solved values and raw units/status, including legitimate excursions outside synthetic ranges; no clipping or fabricated gap filling |
| Rerun comparison | Two fresh restorations of the same exported dynamic baseline; identical time/keys/discrete values; analog `abs(a-b) <= max(1e-6, 1e-6*max(abs(a),abs(b)))` in the declared same unit |
| SDK acknowledgement | RunDynamics/stop dispatch booleans are not completion; inspect activities, time and solve status |
| Timeout/cancellation | Report outcome unknown, request stop only for the owned run, confirm idle before cleanup/retry; if confirmation fails, retain its identity and diagnostics rather than close/delete blindly |
| Failed-attempt artifacts | Retain the owned copy, prepared/input fingerprints and diagnostics for investigation; no automatic deletion during feasibility work |
| Troubleshooting | Work through SDK/bitness/netfx, assembly resolution, normal session, libraries, initialization, dt, read coherence and snapshot semantics; record attempts before declaring a genuine external blocker |

The initial numeric bindings are discovered facts, not a requirement to invent ten variables.
The physical proof is not accepted if its mapping, baseline, cadence or units are unverified.
Changing the pilot's time/target/tolerance contract requires spec review; documented API-load
and initialization remedies within these bounds do not. No original model or unrelated session
may be overwritten, renamed or closed. Never call CloseOpenSimulations in the adapter.

### Capture, replay and commands

| Contract | Fields / behaviour |
|---|---|
| Private capture files | `truth/process-capture/{samples.jsonl,process-labels.jsonl,manifest.json}`; UTF-8/LF, sorted keys, compact JSON, nonfinite values forbidden |
| Canonical row order | Samples ordered by UTC then point ID; labels by logical event start/ID; stable IDs derived from experiment inputs and logical event identity |
| Manifest schema 1 | Completed status; source contract and points; original generation backend; origin/raw time basis/grid; requested/actual bounds; counts; profile/model/mapping/baseline hashes; effective seed where relevant; content hashes |
| Capture identity | SHA-256 of canonical manifest payload excluding its own capture_id; file hashes exclude paths/execution time; recompute and validate all referenced bytes before replay acceptance |
| Execution diagnostics | Separate private `execution.json` records wall times/speed, local paths, owned run ID and failed/partial operation evidence; excluded from canonical capture identity |
| Commit protocol | Fresh destination; stage private files, verify rows/counts/hashes, replace data files, then publish completed manifest last; no multi-file transaction claim |
| Path safety | Fixed capture filenames only; refuse symlinks/reparse redirects at destinations and capture files; reject unsafe manifest paths, oversize inputs and incomplete/corrupt archives |
| Privacy | New answer-bearing files only under truth; POSIX dirs/files 0700/0600; Windows user-controlled ACL inheritance, explicitly report this local separation rather than claim a new access-control service |
| Replay cursor | capture_id, selection hash, next absolute sample position; reject another capture/selection; replay never changes original data |
| Short replay | Return intersection with available declared history, status `end_of_history`, actual bounds/counts and exit 0; never tile or interpolate; malformed/partial capture exits 1 |
| Output summary | JSON object with operation/status/requested/effective backend, original backend/hash for replay, counts, requested/actual history and private result paths; no default sample/label dump |
| Exit codes | 0 completed operation or honest end-of-history; 2 invalid options/typed usage; 1 unavailable/failed/incomplete run; no benchmark exit 3 |

| Command | Required inputs | Defaults / rejected combinations |
|---|---|---|
| `source probe` | `--backend aveva --model PATH --sdk-root PATH --out FRESH_DIR` | Bounded step/restore on owned copy; report and prepare usable baseline; no portable implicit probe |
| `source capture` synthetic | `--origin UTC` | backend=synthetic, profile=reference-v1, seed from explicit option then TSSOURCE_SEED then 42; seconds=86400, step-seconds=1; fresh output as described below; reject physical-only arguments |
| `source capture` physical | `--backend aveva --prepared DIR --sdk-root PATH --installation PATH --origin UTC` | seconds=3600, step-seconds=1; verify private prepared artifacts/baseline; fresh output as described below; reject explicit synthetic seed/profile arguments; require explicit installed APS root |
| `source replay` | `--capture DIR` | start=capture origin, seconds=available remainder, points=all; optional explicit seconds/start/point selection; no backend switch or source write |

An explicit `--out` must name a fresh directory. If capture output is omitted, bootstrap
creates a unique fresh child under TSSOURCE_OUT or its existing default parent; probe requires
an explicit destination. SDK/model paths are trusted nonsecret inputs and are never guessed
on portable runs. `--prepared` is G4's precise form of G3's reviewed model/baseline inputs.
The physical capture installation root is a trusted invocation input, separate from the SDK
package root. Never infer it, search for it or persist it in prepared metadata. On another
authorized workstation, the caller supplies its local root; existing runtime/library
fingerprints must match the prepared proof before capture. Missing `--installation` is a
usage error (exit 2); an unusable installation or identity mismatch is a handled failure
(exit 1). Synthetic/replay reject physical-only arguments. Probe retains its derivation from
the explicitly selected installed example model's location.

No generic scenario loader or editable command script is introduced; the two pilot inputs
are a versioned built-in fixture. Later YAML work targets the same typed request boundary.

```mermaid
erDiagram
    SOURCE_CONTRACT ||--|{ SOURCE_POINT : declares
    SOURCE_CONTRACT ||--o{ CAPTURE : describes
    CAPTURE ||--|{ CLEAN_SAMPLE : contains
    CAPTURE ||--o{ PROCESS_LABEL : explains
    CAPTURE ||--o{ REPLAY_CURSOR : binds
```

A contract declares points/policies. Captures preserve values and separate explanations;
cursors identify exact positions in one immutable capture.

## Design

| Layer | Classes/modules | Single responsibility | Ports |
|---|---|---|---|
| Domain | `process_source/{model,mapping,capabilities,capture}.py` | Typed source/time/identity/capture invariants | None |
| Domain | `process_source/synthetic/{profile,dynamics,state}.py` | Pure reference recurrence and continuation | Innovations passed as native values |
| Application | `process_source.py`, `source_selection.py` | Small source/storage/session protocols and validated selection | ProcessSource, CaptureStore |
| Application | `synthetic_source.py`, `aveva_capabilities.py`, `aveva_capture.py`, `capture.py`, `run_process_source.py` | One operation per module | SignalDraws, AvevaSession, CaptureStore, monotonic deadline port |
| Infrastructure | `signal_draws.py`, `process_capture.py`, `aveva/{runtime,session,recording}.py` | Counter normals, JSON storage, vendor adaptation and recorded transport | Implements the application ports |
| Interfaces/bootstrap | Existing CLI and composition root | Parse/present and instantiate only selected adapters | Receives ready operations |

```mermaid
classDiagram
    class ProcessSource {
        <<interface>>
        execute(request, state) SourceResult
    }
    class CaptureStore {
        <<interface>>
        commit(capture) CaptureRef
        read(capture_id) Capture
    }
    class AvevaSession {
        <<interface>>
        inspect_owned() Capabilities
        advance_and_read() SolvedBatch
    }
    class GenerateSynthetic
    class CaptureAveva
    class ReplayCapture
    GenerateSynthetic ..|> ProcessSource
    CaptureAveva ..|> ProcessSource
    ReplayCapture ..|> ProcessSource
    CaptureAveva --> AvevaSession
    CaptureAveva --> CaptureStore
    ReplayCapture --> CaptureStore
```

Source implementations share the value contract, not the same state capabilities. Capture
and replay depend on storage; only the physical implementation depends on a vendor session.

| Pattern | Where | Why / alternative |
|---|---|---|
| Ports/adapters and Strategy | Source/session/store boundaries | Interchange backends without framework leakage; avoid a framework-driven domain |
| Immutable value objects | Requests, samples, profiles and cursors | Validate once; avoid mutable shared configuration |
| Counter-addressed draws | SignalDraws adapter | Chunk/point stability without serializing opaque numerical RNG state |
| Completion manifest | Private capture store | Detect partial/corrupt output with simple files; no new database/service |
| Explicit capability selection | Bootstrap | Avoid vendor imports and hidden fallback on portable machines |

| SOLID principle | Application |
|---|---|
| S | Keep numerical rules, SDK loading, stepping, recording and file publication separate |
| O | Add a backend by implementing the source/capability ports |
| L | Validate capabilities before execution; do not pretend AVEVA has native synthetic state |
| I | Split draws, session, storage and deadline ports rather than a universal simulator object |
| D | Operations depend on Protocols; only bootstrap wires concrete adapters |

## Security and threat model

All new input/CLI, SDK/session, private file and replay boundaries were assessed for STRIDE.
Data is fictional process/evaluation material. No new credential or network endpoint is introduced.

| Threat | Surface | Mitigation | Focused verification |
|---|---|---|---|
| Spoofing | Model/SDK/installation/capture identity | Explicit trusted roots, version/content hashes and owned model name | Wrong model/capture identity rejected; missing/invalid installation or fingerprint mismatch fails without fallback |
| Tampering | Model XML, mappings and capture bytes | Reject DTD/entities; validate native schema/units; verify canonical hashes before read | Invalid mapping and modified/truncated archive cases |
| Repudiation | Experiment changes and attempted remedies | Separate actual input/confirmed-time/provenance and attempt records | Pilot/probe smoke reconciles actual records; no platform-audit claim |
| Information disclosure | Private truth and errors | Fixed truth destinations, unchanged consumer catalogue, separate label projection, bounded safe errors | Privacy/label projection and unsafe-path cases |
| Denial of service | Input size, rows and stalled SDK | Frozen limits, bounded batches/deadlines, owned-run stop verification | Oversize/timeout/stalled-time parameterized checks |
| Elevation of privilege | Explicit physical commands | Offline disposable target only; no arbitrary expressions, global close or live endpoints | Owned-session recording and before/after original/session inventory |

## Validation plan

Use six compact smoke groups plus required acceptance duration/seed comparisons, not a
combinatorial matrix. Preserve AC markers on portable checks. Licensed tests are explicitly
selected and have no AC markers; matching permitted recordings provide portable adapter
regressions. Live proof remains separately required and bound to code/model/settings hashes.
Register an `aveva_live` test marker and an explicit `--aveva-live` pytest option. Default
collection skips those unmarked-for-AC live tests without importing the SDK. An enabled run
requires explicit `--aveva-sdk-root` and `--aveva-model` test options; no ambient path probing.
These test selectors are not source/backend configuration or a new platform service.

| Behaviour / requirement | Check | Evidence |
|---|---|---|
| B01 / RT02 / RT17 | `test_source_contract.py` | Default selection, invalid input, raw-time mapping, complete source contract and nullable policies |
| B02 / RT02 / RT28 | `test_aveva_capabilities.py` plus selected live capability smoke | Current adapter against permitted actual records; actual owned step/restore and credible channel inventory |
| B03 / RT17 / RT28 | `test_synthetic_source.py` | Noiseless response/gain checks; seeds 17/29/43; 24h chunks/restored state; extra point/order; labels |
| B04 / RT02 / RT17 / RT28 | `test_process_capture.py` | Round trip, canonical hashes, corruption/unsafe input, wrong cursor and one-hour-history boundary |
| B05 / RT02 / RT17 / RT28 | `test_aveva_capture.py` plus selected live pilot | Two actual baseline runs; one-hour coherent grid; overlapping labels; stalled/rollback/incoherent read failures |
| B06 / RT02 / RT28 | `test_process_source_invocation.py` | Portable imports/help/collection/run/replay, explicit unavailable physical path and separate summaries; missing installation exits 2; unusable installation or mismatched fingerprints exits 1 before capture; portable paths reject physical-only inputs |
| RT02 verification | Compare declared source contract with actual probe/capture examples | Owner/interface/fields/identity/time/limits/policy/history reconciliation before acceptance |
| RT17 verification | Periodic, exception and lab examples | Evaluated samples never become a universal arrival denominator |
| RT28 contribution | Captured counts/coverage/grid/bytes/duration/speed | Measured inputs only; complete capacity spreadsheet/projection proof remains outside 005 |
| STRIDE mitigations | Same six smoke groups with representative failures | Each threat row has the corresponding explicit case; no new security test programme |

Run the deterministic suite and `sdd item verify` for the current approved card. Missing SDK
means physical integration is unavailable, not passed. Normal CI needs no licensed installation
or proprietary model. If permitted real recordings cannot be shared, report that constraint;
do not fabricate proof, ignore markers or change the harness to obtain a green result.

## Architecture decisions

| ADR | Decision | Status | Relationship |
|---|---|---|---|
| [0033](../../docs/architecture/decisions/0033-separate-signals-faults-and-scenario-evidence.md) | Separate source, fault and scenario deliverables | Proposed | Retains programme boundaries |
| [0035](../../docs/architecture/decisions/0035-support-portable-generation-and-explicit-backend-selection.md) | Portable default and explicit optional backends | Proposed | Supersedes 0034 |
| [0036](../../docs/architecture/decisions/0036-expose-source-operations-through-local-commands.md) | Local source commands and honest history boundary | Proposed | Refines 0035 |
| [0037](../../docs/architecture/decisions/0037-size-execution-specifications-by-complete-contracts.md) | Complete concise contracts rather than a line cap | Proposed | Supersedes former local size constraint |
| [0038](../../docs/architecture/decisions/0038-isolate-the-local-aveva-sdk-and-runtime.md) | Optional netfx bridge and owned model lifecycle | Proposed | Implements the physical boundary |
| [0039](../../docs/architecture/decisions/0039-preserve-process-captures-with-verified-manifests.md) | Canonical private capture and counter-addressed reference draws | Proposed | Implements portable reproduction |
| [0044](../../docs/architecture/decisions/0044-require-explicit-installation-root-for-physical-capture.md) | Explicit physical capture installation root | Proposed | Refines 0036 |

ADR-0032 remains a future scenario-workflow proposal, not an accepted 005 implementation.
Promote applicable ADRs only after G4 passes; no human approval record is edited by the agent.

## Documentation impact

| Document | Change | Upkeep reason |
|---|---|---|
| `docs/architecture/README.md` | Add source/port module map and execution flow | New layers/modules |
| `docs/architecture/deployment.md` | Show external Windows authoring and Compose consumption | Explicit runtime boundary |
| `src/tssource/README.md` | Commands, optional setup, time/provenance and failure examples | Public interface |
| Root README and generated status/traceability | Truthful portable/physical capability and current gates | Product entry and sync |
| `docs/architecture/decisions/README.md` | Index these decisions and final statuses | Decision record |
| Dossier teaching guide | Explain contracts, reference model, SDK lifecycle, capture/replay and smoke proof | Every card's definition of done |
| `docs/learn/glossary.md` | Define physical capture, replay and backend provenance | New terms |

## Out of scope

| Exclusion | Reason | Owner |
|---|---|---|
| Nine sensor faults and schedules | Separate observed-value transformation | Future fault dossier |
| YAML scenario language, ranked evidence and MCP | Explicitly deferred interaction/research slice | Future scenario dossier |
| Five-site physics or full equipment-profile renderer | One justified reference/physical flowsheet only | Later scoped work |
| Consumer events, historian compression and acquisition checkpoints | Capture is a private generator artifact | Acquisition dossiers |
| Remote solver service or containerized proprietary desktop | No new platform runtime approved | Separate deployment decision |
| Real plant control, live historian writes or licensing changes | Fictional authoring only | Not authorized |
| Full capacity/industrial accuracy claims | No corresponding measured platform proof | Later requirement delivery |
