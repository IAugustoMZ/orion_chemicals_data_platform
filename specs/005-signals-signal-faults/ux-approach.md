# Approach · 005 · Portable process time series with optional AVEVA

> **Phase 3 · Structure**, closed by **G3 · Approach approved** (both reviewers).
> [PRD](prd.md) · [backlog](backlog.md) · [lifecycle](../../harness/lifecycle.md#phase-3-structure).
> Proposed interactions below are not implemented commands. G4 freezes exact arguments and schemas.

## Is a prototype needed?

No interface prototype is needed. Existing `plant build`, `catalog build` and `bench` commands
establish the local invocation/error conventions. A command walkthrough and output contract
are enough to review usability. A mocked screen or fake simulator would not establish the
uncertain dynamic capability. The real AVEVA connection/step/restore proof remains an early
build task after G4, with a few smoke checks and documented troubleshooting.

Read-only feasibility research can continue before G4. This phase does not install the SDK,
launch a simulation, create a host service or change implementation files.

## Interface approach

### Audiences and boundaries

| User | Entry point | Result |
|---|---|---|
| Developer without AVEVA | Thin command with omitted or explicit `synthetic` backend | Fresh seeded reference-process values and optional private capture using normal project dependencies |
| Process modeller on licensed Windows host | Explicit physical capability probe, then capture | Reviewed model/sensor inventory, confirmed simulated trajectory and separately reported physical proof |
| Reliability engineer | Capture/replay commands and private capture manifest | Reproducible source, concurrent intervention explanations and actual available history |
| Acquisition implementer | Callable typed source and replay operations | Clean samples with original policy metadata; process labels available as a separate trusted projection |
| CI | Portable source/replay smoke checks and recorded adapter regressions | Tests without vendor installation; no claim of a newly executed physical run |

The primary goal remains successful AVEVA feasibility and capture. Synthetic is the portable
default, not evidence of physical success. Investigate compatibility/session, model dependencies,
dynamic initialization, time/status and snapshot problems through documented safe attempts.
A proven external blocker may leave physical work pending while portable delivery continues.

### One backend per run

| Backend | Selection and inputs | Success means | Does not mean |
|---|---|---|---|
| `synthetic` | Default; explicit seed/profile, UTC origin, period and grid | Seeded coherent reference process with declared numerical limits | Calibrated plant physics or a successful AVEVA run |
| `aveva` | Explicit; licensed host, owned model copy, baseline and reviewed mappings | Solved coherent samples at actual confirmed simulated times | Dispatch acknowledgement, arbitrary solver-state portability or bitwise fresh reruns |
| `replay` | Explicit replay operation; accepted capture/hash, selection and requested interval | Exact available logical rows with explicit coverage/end-of-history | New physical history or unlimited duration |

Backend choice and effective inputs are resolved once at the boundary. No automatic host
probing or switch occurs for portable defaults. A requested physical failure stays a failure,
with a suggestion to start a new explicit synthetic or replay run. Mixed-mode rows cannot
share a run. Unsupported capability/grid/unit/mapping errors are visible before side effects.

### Proposed command workflow

Extend the existing `tssource` CLI with a `source` group, rather than a separate script,
web server or dashboard. These are ordinary Python operations and do not require MCP.
The names and option spellings are review proposals; G4 supplies exact bounded contracts.

```bash
poetry run tssource source probe --backend aveva --model <fictional-model.simx> --out data/ts_source/aveva-probe-01
poetry run tssource source capture --backend synthetic --profile reference-v1 --seed 17 --origin 2026-01-01T00:00:00Z --seconds 86400 --step-seconds 1 --out data/ts_source/synthetic-17
poetry run tssource source capture --backend aveva --prepared data/ts_source/aveva-probe-01 --sdk-root <trusted-sdk-root> --installation <installed-aps-root> --origin 2026-01-01T00:00:00Z --seconds 3600 --step-seconds 1 --out data/ts_source/aveva-pilot-01
poetry run tssource source replay --capture data/ts_source/aveva-pilot-01/truth/process-capture --seconds 21600
```

- `probe` explicitly targets physical capability. It first reports availability and mapping,
  then runs the approved bounded step/restore smoke against a disposable owned model copy.
  It is not a read-only inspection command; the source example and unrelated sessions remain
  untouched. A failed check explains the current hypothesis and what to try next.
- `capture` with no backend selects `synthetic`, using the versioned reference profile.
  Explicit input options take precedence; seed/output defaults may reuse existing
  `TSSOURCE_SEED`/`TSSOURCE_OUT` conventions. Always report the effective values. Physical
  mode rejects a meaningful synthetic seed/profile option rather than pretend it controls
  the solver. G4 specifies unambiguous option combinations and defaults.
- The physical capture is one selected existing flowsheet and about ten justified channels.
  Select from actual equipment and sensor/control coverage, not arbitrary variable count.
  The approved fixture supplies at least two overlapping process inputs; no arbitrary code,
  YAML scenario loader or runtime model-editing language is introduced in this slice.
- Physical capture requires an explicit `--installation` root alongside `--sdk-root` and the
  verified `--prepared` artifact. The installation root is invocation input and is neither
  inferred from prepared files nor stored in their metadata.
  On another authorized workstation, the caller supplies its local installation root; existing
  runtime/library fingerprint checks must still match the prepared proof before capture.
  The SDK package and installed APS tree are separate inputs. The probe retains its existing
  derivation from the explicitly selected installed example model's location.
- `replay` validates an accepted private capture before reading and uses its original time
  basis. With no explicit start, start at the available history origin. The example's
  six-hour request over a one-hour pilot returns that hour with an explicit coverage shortfall
  and end-of-history. It must not silently claim six hours, tile data or interpolate gaps.
- Replay's source is read-only. The callable returns values/cursor and separate labels;
  the CLI reports coverage/counts/hash rather than print answer-bearing sample/label rows
  by default. This is not an acquisition event export command.
- Use a fresh destination for each probe/capture attempt, one owner at a time. Existing output
  is not overwritten. Following interruption, diagnose whether the owned solver operation
  actually stopped before retrying; never treat timeout as proof that mutation did not occur.

### What the engineer sees

| Surface | Required information |
|---|---|
| Successful run summary | Requested/effective backend; profile/model or capture identity; actual point/sample counts; requested/actual history; completion status and private paths |
| Replay summary | `replay` mode plus original generation backend/hash; requested versus returned coverage; explicit end-of-history when shorter |
| Physical diagnostic | Operation, known simulated time/status, timeout/convergence/capability problem, owned-run state and safe next action |
| Portable diagnostic | Invalid field/capability/capture, reason and correction; no attempted AVEVA discovery |
| Source contract and mapping | Owner, interface/version, time reference, limits/concurrency, available history; equipment, measurement role, unit/type and scan policy |

Unknown options, invalid argument combinations or invalid typed input return usage exit 2.
Handled runtime/unavailability/convergence/capture-integrity failures return exit 1 on stderr.
Exit 0 means the declared operation completed honestly. Valid replay can return less than
requested at end-of-history, but its summary/result must explicitly identify that fact and
actual coverage. A failed mandatory check or incomplete capture never returns success.
The benchmark-only exit 3 has no meaning here. G4 fixes the exact structured statuses.

### Private data and reproducibility

| Artifact or value | Purpose and audience |
|---|---|
| Clean-sample projection | Point ID, UTC/raw elapsed time, value/unit/type and policy; trusted downstream caller, without process-label payload |
| Separate process-label projection | Intended/confirmed process-input times, affected points and parameters; evaluator only |
| Private `truth/process-capture/` | Accepted values, separate labels and completion manifest; generator/replay input, not consumer event publication |
| Private execution/capability report | Runtime/builds, meaningful attempts, actual solver/time/status and measured run duration/speed; physical investigator |
| Canonical provenance | Requested/effective source, generation backend, capture hash and model/profile/mapping/baseline versions; experiment reproduction |

Publish a capture completion manifest last after its data has been staged and verified.
A reader validates schema/counts/hashes and actual coverage; files alone do not prove completion.
A partial run may leave diagnostics but cannot be accepted as a complete capture. Preserve the
existing plant/catalogue bytes; all new answer-bearing files remain under `truth/`. This is
local artifact separation, not a permission service or the later broad answer-key leak guard.

Reproducible logical content excludes output path, wall-clock execution time and chunk choice.
Keep measured execution timing separately and report it as observation, not projected capacity.
Synthetic seeds/state and exact replay have stronger equality contracts than fresh physical
solver runs; never combine those statements into a generic claim of identical backends.

### Runtime and ownership

AVEVA remains an external licensed Windows authoring application. The explicit host-side
Python command connects to it through the matching SDK; it is not claimed to run inside the
Linux containers. Synthetic and replay operate through the normal Poetry/Compose environment.
A persistent host platform service, remote sharing or a new runtime requires separate policy
review before implementation.

The command owns a disposable fictional model, a bounded run and its output directory. It
cannot write to a plant/PLC/DCS/historian, inspect licensing secrets, close unrelated simulations
or overwrite the source model. Optional vendor imports occur only after explicit physical
selection. No AVEVA process, file or network dependency is touched by synthetic/replay startup.

```mermaid
sequenceDiagram
    actor Engineer as "Reliability engineer"
    participant Entry as "Source command"
    participant Source as "Selected source operation"
    participant Store as "Private capture boundary"
    Engineer->>Entry: Select backend and bounded inputs
    Entry->>Entry: Validate capability, mapping and destination
    Entry->>Source: Invoke only selected operation
    alt Physical capability or capture
        Source->>Source: Verify owned state, actual time and solved batches
    else Portable generation
        Source->>Source: Generate from declared profile, seed and state
    else Replay
        Source->>Store: Verify accepted capture and available history
    end
    Source-->>Entry: Samples, separate labels, provenance and actual coverage
    opt Successful new capture
        Entry->>Store: Stage data then publish verified completion
    end
    Entry-->>Engineer: Explicit status, source identity, counts and coverage
```

Participants are roles and operations, not tool nodes. Validation occurs before execution;
only a completed new capture reaches the publication step. The final summary identifies the
source and actual coverage so an engineer can distinguish generation, failure and history end.

### Smoke checks and physical proof

Keep the six smoke groups from the backlog: source request, connection/step/restore, seeded
synthetic generation, capture/replay, physical pilot and portable invocation. Add only the
listed representative failure cases. Required long-duration/seed acceptance checks still apply.

Normal CI replays permitted recorded SDK interactions through the current adapter and runs
fresh synthetic/replay checks. The licensed workstation runs the real capability smoke and
physical pilot separately. Bind recordings/live results to adapter/model/settings versions.
A skip is not a pass, fabricated recordings are not live proof, and green portable CI does
not establish a fresh AVEVA execution. Continue troubleshooting physical feasibility while
portable work advances; preserve a visibly pending/blocked physical outcome when necessary.

MCP, YAML scenario-as-code, ranked findings, sensor defects and fault schedules stay with
future dossiers. The earlier scenario-language approach and its literature are preserved in
[migration-scenario-approach.md](migration-scenario-approach.md) for that later work.

## Prototype (optional)

Not applicable. Command examples, the source-selection table and the following walkthrough
are the interface review artifacts; no mock UI or simulator code is introduced at G3.

## How we validate the approach

Walk through these cases now; execute the focused checks during build after G4.

1. On a machine without AVEVA, omit the backend and generate the reference profile. Identify
   `synthetic`, seed/profile/version, ten channel roles, separate labels and 24-hour coverage.
2. On this Windows host, explicitly probe an owned physical model. Inspect actual solved-time
   advancement and restored state. If connection/stepping fails, explain the next documented
   troubleshooting attempt instead of treating the portable backend as physical success.
3. Capture the one-hour physical pilot with overlapping inputs. Find requested and confirmed
   application times, the mapped sensor inventory, provenance and measured run duration.
4. Replay that capture without AVEVA using a six-hour request. Identify the actual one-hour
   result and end-of-history; no extra observations appear. Compare logical rows across
   different partitions and restored replay positions.
5. Trigger an unavailable backend, invalid mapping, stalled step or corrupt capture. Confirm
   a clear non-success outcome, no silent substitution and no completed partial capture.
6. Continue portable work if a real physical prerequisite remains blocked. Report physical
   acceptance separately; synthetic success cannot close the active AVEVA goal.

G3 commits us to this callable boundary plus a thin local command, explicit source identity,
private capture/replay and an external Windows-authoring boundary. It does not establish local
licence capability or freeze implementation schemas/numerical tolerances. Changing the command
spelling is inexpensive before G4; changing time/provenance semantics after capture would affect
all backends and is the larger risk to resolve here.

G3 chat review selected all three recommendations: extend the existing `tssource` CLI;
return explicit end-of-history and actual coverage with exit 0 for valid short replay;
and use one explicitly mutating capability probe on a disposable owned copy, preserving
original models and unrelated sessions. These selections await content-bound terminal
approvals; no agent approval or live simulator proof is implied.
