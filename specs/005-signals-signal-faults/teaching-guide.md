# Teaching guide · 005 · Portable process time series with optional AVEVA

> Six-card implementation reviewed after G4. Native contracts, the optional licensed
> capability probe, portable seeded generator and private capture/replay now exist.
> Card 05 implements full-hour physical capture; its live numerical evidence is reported
> separately in validation.md. Card 06 exposes the source operations through the existing CLI.
> All six cards are merged and G5 passed. G6 remains pending: independent review found
> physical event-ID collisions across experiments and an unhandled calendar-limit error.
> See the [review evidence](evidence/g6-review.md) and [validation findings](validation.md#code-review).

## 1. The problem in plain words

A time series is a sequence of values associated with instants. A process measurement often
changes because other equipment or operating conditions changed. Generating unrelated random
numbers misses those relationships. A sensor defect is different again: the physical process
may be healthy while its observed value is wrong. This dossier creates the clean reference;
the later fault dossier changes observations separately.

We have one licensed AVEVA workstation. Card 02 demonstrates real connection, coupled channels,
a solved one-second step and two baseline restorations. Card 05's longer capture has its
own separately recorded acceptance evidence in validation.md.
Other machines need useful fresh data
without that installation. The accepted design therefore has a small seeded synthetic
reference process, optional physical capture, and replay of accepted captured values.

## 2. Requirements served

| Requirement | Meaning here | Planned proof |
|---|---|---|
| RT02 | A source states what it exposes, who owns it, how time/identity work and what history is available | B01/B02/B04: compare the contract with actual probe/capture examples |
| RT17 | An evaluation grid is not automatically a source-arrival schedule | B01/B03/B04/B05: retain null expected intervals for exception/lab policies |
| RT28 | State actual measured fixture inputs without pretending they prove plant-wide capacity | B02-B06: counts, grid, coverage, bytes and elapsed run time |

The [traceability matrix](../../docs/requirements/traceability.md) records progress. None of
these fixtures completes platform completeness scoring or the full capacity spreadsheet.

## 3. Architecture before and after

The pre-dossier implementation builds plant/catalogue metadata and offers benchmark load.
Card 03 supplies a portable process-source renderer through Python; card 06 supplies source
commands. Card 01 adds the native domain and
application selection boundary described in the [module map](../../docs/architecture/README.md#34-process-source-contracts).

```mermaid
flowchart LR
    C["Existing commands"] --> B["Bootstrap"]
    B --> P["Plant and catalogue operations"]
    B --> K["Benchmark operation"]
```

The approved target adds a source boundary with portable and physical adapters.

```mermaid
flowchart LR
    C["Source commands"] --> U["Native source operations"]
    S["Seeded reference process"] --> U
    A["<img src='https://cdn.simpleicons.org/python/3776AB' width='28' height='28'/><br/>Python SDK adapter"] --> U
    A --> V["<img src='https://www.aveva.com/content/dam/aveva/images/logos/aveva/header-logo.svg' width='64' height='28'/><br/>AVEVA<br/>owned external model"]
    U --> F["Private accepted capture"]
    R["Read-only replay"] --> F
```

Native operations accept ordinary typed values, so the rest of the application does not
need .NET objects. Only the physical adapter touches the licensed application. The capture
boundary makes accepted values reusable without rerunning that application.

## 4. Decisions and the alternatives that lost

| Decision | Selected approach | Alternative and tradeoff | Record |
|---|---|---|---|
| Deliverable boundaries | Source now, faults and YAML/MCP later | One combined dossier was too broad | [0033](../../docs/architecture/decisions/0033-separate-signals-faults-and-scenario-evidence.md) |
| Portable generation | Synthetic default plus optional physical and replay | Replay alone cannot generate a new experiment | [0035](../../docs/architecture/decisions/0035-support-portable-generation-and-explicit-backend-selection.md) |
| Human invocation | Existing CLI over callable operations | Another script/web service adds entry points without proving physics | [0036](../../docs/architecture/decisions/0036-expose-source-operations-through-local-commands.md) |
| Physical installation selection | Capture receives an explicit installation root and verifies runtime/library fingerprints | Persisting the path binds prepared evidence to a workstation layout | [0044](../../docs/architecture/decisions/0044-require-explicit-installation-root-for-physical-capture.md) |
| Specification size | Concise complete contracts by card | A fixed line cap conflicted with the required template | [0037](../../docs/architecture/decisions/0037-size-execution-specifications-by-complete-contracts.md) |
| SDK integration | Optional local netfx adapter with owned model copies | Vendored/global dependencies break portability/governance | [0038](../../docs/architecture/decisions/0038-isolate-the-local-aveva-sdk-and-runtime.md) |
| Reproduction | Canonical capture/manifest and counter-addressed synthetic innovations | Solver reruns and opaque RNG snapshots cannot promise the same replay contract | [0039](../../docs/architecture/decisions/0039-preserve-process-captures-with-verified-manifests.md) |
| Durable physical baseline | Rename one snapshot in a private owned export, reload and verify | SDK rename acknowledgements did not establish the exported name or restoration | [0040](../../docs/architecture/decisions/0040-verify-durable-owned-dynamic-baselines.md) |
| Immutable streaming result | Numerical prepass plus repeatable lazy samples | Buffering a day exceeds the bound; mutating a result makes continuation consumption-dependent | [0041](../../docs/architecture/decisions/0041-stream-synthetic-values-from-native-state.md) |
| Verified capture reads | Full integrity/schema/grid validation before a checked lazy sample stream | Validating only at the last row exposes bad data; materializing all rows breaks the buffer contract | [0042](../../docs/architecture/decisions/0042-verify-captures-before-streaming-replay.md) |
| Physical completion | Capture-specific native port, coherent samples and confirmed setpoint units | Dispatch-only publication cannot establish actual completion | [0043](../../docs/architecture/decisions/0043-confirm-physical-capture-before-publication.md) |

ADR-0034 records the superseded AVEVA/replay-only direction. ADR-0032 and the archived
scenario approach remain research input for the future YAML scenario dossier. They do
not authorize that implementation in 005.

## 5. The design: layers, classes and patterns

`ProcessSource` and `CaptureStore` are implemented ports. `GenerateSynthetic` and
`ReplayCapture` implement the source boundary. `WriteCapture` and `PrivateCaptureStore`
implement publication of complete native results. `CaptureAveva` implements the physical
source through `AvevaCaptureSession`; the separate capability operation prepares its baseline.

```mermaid
classDiagram
    class ProcessSource {
        <<Protocol>>
        execute(request, state) SourceResult
    }
    class GenerateSynthetic
    class CaptureAveva
    class ReplayCapture
    class WriteCapture
    class PrivateCaptureStore
    class AvevaSession {
        <<Protocol>>
    }
    class CaptureStore {
        <<Protocol>>
    }
    GenerateSynthetic ..|> ProcessSource
    CaptureAveva ..|> ProcessSource
    ReplayCapture ..|> ProcessSource
    CaptureAveva --> AvevaSession
    CaptureAveva --> CaptureStore
    ReplayCapture --> CaptureStore
    WriteCapture --> CaptureStore
    PrivateCaptureStore ..|> CaptureStore
```

| Abstraction | One responsibility | Why separate |
|---|---|---|
| SourceContract/SourcePoint | Declare identity, type, unit, time and policy | Prevent assumptions from leaking between backends |
| SourceRequest/SourceResult | Describe one bounded operation and its actual outcome | Separate requested history from available history |
| SourceCapabilities | State supported operations and continuation | A physical snapshot is not native synthetic state |
| SyntheticState/SignalDraws | Keep recurrence history and provide addressed innovations | Chunk boundaries must not consume a different random stream |
| AvevaSession | Confirm owned execution, time/status and coherent reads | Keep vendor objects and asynchronous behaviour out of numerical rules |
| CaptureStore/replay cursor | Preserve accepted data and exact positions | Detect corruption and wrong-history continuation |

| Pattern / principle | Application |
|---|---|
| Ports/adapters and dependency inversion | Operations depend on Protocols, bootstrap supplies adapters |
| Strategy and open/closed | A new backend implements a contract rather than changing every caller |
| Immutable value objects | Validate source/time/configuration invariants once |
| Single responsibility | Separate SDK loading, stepping, pure dynamics and file publication |
| Interface segregation | Small session/store/draw ports instead of one universal simulator object |
| Liskov substitution | Validate capabilities instead of pretending all backends share state semantics |

The implemented physical slice has a narrower class boundary:

```mermaid
classDiagram
    class InspectAveva {
        run() AvevaProbeResult
    }
    class AvevaSession {
        <<Protocol>>
        prepare()
        read() AvevaFrame
        step()
        restore()
        assert_isolated()
        export() digest
    }
    class SdkSession
    class CoherentReader
    class OwnedModelAccess
    class VendorCalls {
        <<Protocol>>
        call() nativeValue
    }
    class SdkBoundary
    InspectAveva --> AvevaSession
    SdkSession ..|> AvevaSession
    SdkSession --> CoherentReader
    SdkSession --> OwnedModelAccess
    OwnedModelAccess --> VendorCalls
    CoherentReader --> VendorCalls
    SdkBoundary ..|> VendorCalls
```

`AvevaSession` is the application port: it expresses experiment actions without SDK managers
or files. `VendorCalls` is an internal infrastructure seam for replaying permitted SDK
results. `OwnedModelAccess` is a facade that binds calls to an owned identity and deadline.
`CoherentReader` is responsible only for a native batch, while the session owns preparation
and preservation. These separate responsibilities let the pure frame checks reject a bad
restore without depending on how the SDK dispatched it. Bootstrap constructs the concrete
session and boundary only on an explicit physical invocation.

## 6. How it behaves at runtime

The portable source validates the whole experiment before requesting any innovation. An
innovation is one normally distributed input to a recurrence; it is not sensor-defect noise.
The profile gives eight continuous channels, one integer pump mode, and a boolean alarm.
The alarm depends on clean observed level even when level is omitted from requested outputs.

```mermaid
sequenceDiagram
    participant Caller as "Python caller"
    participant Source as "GenerateSynthetic"
    participant Draws as "SignalDraws"
    participant Dynamics as "Pure dynamics"
    Caller->>Source: Logical experiment, execution slice, optional continuation
    Source->>Source: Validate profile, identities, grid, total work and state
    loop Each instant in the bounded numerical prepass
        Source->>Draws: Seed, stable identity, purpose, absolute index
        Source->>Dynamics: Previous response/noise/history and native innovations
        Dynamics-->>Source: Next immutable state
    end
    Source-->>Caller: Final continuation, separate onset labels and lazy samples
    Caller->>Source: Consume sample iterable
    Source->>Dynamics: Reconstruct identical trajectory from incoming state
    Source-->>Caller: One instant of canonical requested clean samples
```

At time zero, responses equal the declared centres and variation is zero. For a first-order
response, `next = target + (previous - target) * exp(-1 / tau)`: after five taus a step's
remaining error is `exp(-5)`, less than 5% of its commanded change. A delay shifts the input
history, not the output timestamp. Sample `i` uses the input over interval `[i-1,i)` delayed
by the table's number of seconds. Setpoint output itself changes immediately at second 1800.

OU means Ornstein-Uhlenbeck: mean-reverting variation. Multiplying the previous value by
`a = exp(-1/tau)` and adding `SD * sqrt(1-a*a) * normal` preserves the intended stationary
variance. The shared driver has tau 60 and SD 0.1; independent channel variation has tau 20
and the table's SD. Driver history retains 21 positions because maximum delay is 20 seconds.
This coupling is declared reference behaviour rather than a fitted physical correlation.

The draw key contains schema/profile, root seed, channel or driver identity, purpose and
absolute index. It excludes the output collection and slice. SHA-256 supplies two 52-bit
open-interval uniforms, mapped by Box-Muller to a native normal. The domain receives that
number through the small `SignalDraws` Protocol and never imports randomness or infrastructure.
The pinned runtime defines exact equality; another platform's math library is not promised
to yield identical bits. Changing the seed changes noisy values but leaves event identities.

The result includes final continuation before the caller iterates. To preserve that immutable
contract without storing a day, a prepass computes only numerical state, then iteration
repeats those calculations and projects requested values. This spends extra CPU to keep RAM
bounded. No files are opened. All ten evaluated channels count against the sample cap even
when only one is selected. The full profile hash and logical request bind continuation;
schema, shape, finite numbers and next-position agreement are checked before any draws.

Labels belong to the logical experiment, not to noisy values or execution calls. A slice
emits an event only when it contains the event's onset. Its interval is the full logical
interval clipped at experiment end. Joining adjacent slices therefore retains one label per
event, including when a label spans several slices. A caller starting after zero must supply
the preceding native continuation. Value samples never contain these private explanations.

The implemented capability probe follows this sequence before any completed physical dataset
is attempted. A step acknowledgement can arrive while the solver still reports busy; an idle
wait and actual time check are distinct requirements.

```mermaid
sequenceDiagram
    participant Probe as "InspectAveva"
    participant Session as "SdkSession"
    participant Reader as "CoherentReader"
    Probe->>Session: Prepare owned model and durable baseline
    Session->>Session: Initialize modes and discover actual channels
    Session->>Session: Preserve export, close owned preparation, import execution copy
    Probe->>Session: Read baseline
    Session->>Reader: Wait idle, bracket batch with actual time
    loop Twice
        Probe->>Session: Execute one native step
        Probe->>Session: Read and verify one-second advance
        Probe->>Session: Restore baseline with state/history options
        Session->>Reader: Confirm restored clock and values
        Session->>Session: Restore prior snapshot preferences
    end
    Probe->>Session: Check original/session isolation and export accepted preparation
```

The named snapshot is made durable in an owned export because the tested SDK's client rename
did not persist in its export. This changes metadata, not process equations, units or values.
The preparation session is closed only after preserving its export. A new unique execution
identity prevents overwriting the original or another simulation. See ADR-0040 above.

The implemented storage path validates native values before publishing a completed capture.
Cards 05/06 expose the longer physical pilot and source CLI, described below.

```mermaid
sequenceDiagram
    actor Engineer
    participant Command as Callable operation
    participant Source as Selected operation
    participant Store as Private store
    Engineer->>Command: Explicit operation and native inputs
    Command->>Source: Validated request
    Source->>Source: Confirm values, source and actual coverage
    Source-->>Command: Samples and separate labels
    Command->>Store: Verify data then commit manifest last
    Command-->>Engineer: Actual source, status and history
```

The important failure is an unknown or nonconverged physical step. The command reports it,
keeps the owned artifacts and does not switch to synthetic output. A retry first checks
whether the previous mutation completed. Global session-close is forbidden.

```mermaid
stateDiagram-v2
    [*] --> Preparing
    Preparing --> Collecting: confirmed baseline
    Collecting --> Verifying: requested solved grid obtained
    Verifying --> Complete: hashes and counts verified
    Preparing --> Failed: unavailable or invalid
    Collecting --> Failed: timeout or invalid step
    Verifying --> Failed: integrity mismatch
    Complete --> [*]
    Failed --> [*]
```

Failed output is diagnostic material, not an accepted capture. Cards 04/05 implement these
states; portable regressions and separately selected licensed runs provide their evidence.

The implemented store has its own smaller state flow. A completed file is evidence only
after all staged rows, counts, sizes and hashes have been checked.

```mermaid
stateDiagram-v2
    [*] --> ValidatingSource
    ValidatingSource --> Staging: complete supported native result
    Staging --> VerifyingBytes: bounded canonical files written privately
    VerifyingBytes --> Publishing: exact staged-byte fingerprints confirmed
    Publishing --> Complete: data replaced, completed manifest published last
    ValidatingSource --> Rejected: inconsistent source or unsafe existing destination
    Staging --> Incomplete: I/O, row, type or grid failure
    VerifyingBytes --> Incomplete: byte mismatch
    Publishing --> Incomplete: completion not published
    Complete --> [*]
    Rejected --> [*]
    Incomplete --> [*]
```

The writer creates a fresh private run and holds at most one complete sample instant while
sorting by UTC then point ID. The source generator's profile order is not a storage order.
Its typed values, raw clock, validity and policy metadata remain unchanged. A failure may
retain private diagnostics, but an absent completed manifest makes the run unaccepted.
Publishing the manifest last is a completion protocol, not a multi-file transaction.

The manifest's identity hashes canonical payload bytes with `capture_id` omitted. Original
contract, normalized selection, logical experiment, actual coverage, provenance, state hash,
counts, sizes and data hashes are included. Wall time, attempt ID, local path and measured
capture-writing speed are in separate `execution.json`; changing them cannot rename the
logical capture. Synthetic state uses a hash of native continuation. Physical state uses
the declared baseline hash, without pretending that a session handle can be replayed.

On read, metadata and process-label metadata are bounded by 2 MiB, rows by 16 KiB, and the
whole archive by 512 MiB. The reader first validates all referenced bytes and complete grids,
then exposes a lazy sample iterable. Iteration reopens only the checked regular file version.
The stamp contains device, inode, mode, size, modification and change metadata. It catches
replacement/visible changes; it supplements full hashes rather than replacing them.

Replay projects stored observations. Its declared recorded points are the intersection of
the original source declaration and the points actually captured. Requesting another source
point fails, rather than reporting a complete result with missing rows. Private labels retain
their original scope, including other affected source points, and are emitted only in their
onset slice. This preserves logical-event identity without inventing active-event context.

A cursor is native immutable data: capture ID, normalized selected-point hash, configuration
hash and the next origin-relative microsecond position. Its configuration includes origin,
logical end and grid, but excludes slice length/read order. Thus `[A,B]` and `[B,A]` can share
a cursor, while `[A]` cannot reuse it. A six-hour request over one recorded hour returns that
hour and end-of-history; a subsequent empty intersection returns no rows and no invented
coverage. Neither operation imports a vendor runtime, regenerates data or writes the capture.
Replay advertises its own approved local query limits rather than inheriting tighter live
extraction caps. The archived source contract still records those original caps. Otherwise
a valid six-hour query could be rejected merely because the original source allowed only
one-hour generation, even though replay reads only the already accepted hour from disk.

## 7. Data and contracts

```mermaid
erDiagram
    SOURCE_CONTRACT ||--|{ SOURCE_POINT : declares
    SOURCE_CONTRACT ||--o{ CAPTURE : describes
    CAPTURE ||--|{ CLEAN_SAMPLE : contains
    CAPTURE ||--o{ PROCESS_LABEL : explains
    CAPTURE ||--o{ REPLAY_CURSOR : identifies
```

Samples and explanations are distinct projections. A capture binds source metadata, ordered
values, separate labels and content hashes. A replay cursor binds to one capture/selection;
it cannot silently resume another file. Physical values retain raw simulation time and units.
The output grid does not invent periodic expectations for lab/exception points.

The exact schema, profile, limits and time formulas are in the approved [spec](spec.md).
Source construction, request validation, synthetic continuation and capture-read validation
now enforce their respective invariants. Capture metadata records original source/request
information; replay returns a recorded-history contract and preserves generation provenance.

## 8. Code tour

Start with existing code, which explains the conventions before the new modules arrive:

1. [CLI](../../src/tssource/interfaces/cli/app.py): parses existing commands and maps handled
   failures to exit 1. Its `source` group delegates typed source options to `interfaces/cli/source.py`.
2. [Bootstrap](../../src/tssource/bootstrap.py): owns adapter construction and environment access.
3. [Plant operation](../../src/tssource/application/plant.py): shows a small Protocol boundary.
4. [Plant model](../../src/tssource/domain/plant/model.py): defines policies and nullable intervals.
5. [Private writer](../../src/tssource/infrastructure/plant_json.py): illustrates staging and cleanup.

An existing construction illustrates why wiring belongs outside the use case:

```python
return BuildPlant(PlantBuilder(), PlantJsonWriter())
```

For implemented card 01, continue in this order:

1. [Time](../../src/tssource/domain/process_source/time.py): `TimeWindow` enforces nonempty
   half-open UTC periods; `TimeBasis` declares zero on the source clock. `map_elapsed` uses
   decimal scaling and nearest-microsecond rounding, retaining the original numeric evidence.
2. [Points](../../src/tssource/domain/process_source/point.py) and
   [mapping](../../src/tssource/domain/process_source/mapping.py): a point carries role,
   equipment, engineering metadata and the existing plant scan class. Binding requires an
   explicit known instrument and exact unit/type compatibility. Range metadata does not clip
   physical excursions. Lab and exception intervals remain null.
3. [Inputs](../../src/tssource/domain/process_source/inputs.py) and
   [requests](../../src/tssource/domain/process_source/request.py): three immutable input types
   prevent a synthetic seed from pretending to initialize a physical solver. Native parameters
   can contain immutable nested tuples, but cannot carry mutable containers or vendor objects.
   The origin and experiment end remain stable when the execution window changes.
4. [Contract](../../src/tssource/domain/process_source/contract.py) and
   [capabilities](../../src/tssource/domain/process_source/capabilities.py): declare what a
   source actually supports. Validation checks the logical experiment's cost before execution,
   so slicing a large request cannot evade its sample limit.
5. [Observations](../../src/tssource/domain/process_source/observation.py),
   [provenance](../../src/tssource/domain/process_source/provenance.py) and
   [results](../../src/tssource/domain/process_source/result.py): values and private process
   explanations have different types. Replay retains original generation identity. Results
   declare actual coverage and a lazy iterable rather than loading a whole archive; later
   producers and storage must validate rows and reconcile counts. A continuation has an
   explicit backend/kind, configuration digest and native state, never a solver object.
6. [Ports](../../src/tssource/application/process_source.py) and
   [selection](../../src/tssource/application/source_selection.py): `ProcessSource` executes,
   while `CaptureStore` preserves and reads accepted content. Protocols keep responsibilities
   narrow and dependencies inward. Selection receives factories rather than constructing
   concrete adapters; later bootstrap wiring supplies them.

The ordering in selection is deliberate:

```python
validate_request(request, contract, capabilities)
factory = self._factories.get(request.backend)
```

Invalid work therefore cannot trigger SDK startup through a factory. The adapter call is
outside a fallback handler: if it fails, its original error reaches the caller. The existing
architecture contracts already cover these subpackages, so no import-linter rule changed.

For implemented card 02, read these modules next:

1. [Physical frames](../../src/tssource/domain/process_source/aveva_capability.py):
   `verify_step` requires an observed one-second advance within one microsecond.
   `verify_restoration` compares clock/shape and the approved analog tolerance, not an SDK
   boolean. The result retains actual baseline, stepped and restored frames.
2. [Probe operation](../../src/tssource/application/aveva_capabilities.py):
   `InspectAveva` runs two cycles and isolation checks before invoking accepted export.
   A failure has no alternate-backend factory to call.
3. [Runtime](../../src/tssource/infrastructure/aveva/runtime.py) and
   [boundary](../../src/tssource/infrastructure/aveva/boundary.py): trusted roots, 64-bit
   Windows and explicit netfx precede vendor imports. Task waits are bounded. Conversion to
   native JSON ends the framework boundary; only this module uses dynamic .NET values.
4. [Initialization](../../src/tssource/infrastructure/aveva/initialization.py) and
   [inventory](../../src/tssource/infrastructure/aveva/inventory.py): model transitions can
   make previously calculated values newly specified. Only the reviewed 18-field allowlist
   can be confirmed, using unchanged values in actual native units. Inventory chooses ten
   justified channels: five ideal PVs, two SPs and three outputs. It does not count every
   solver variable as a sensor. Controller names remain the explicitly scoped equipment IDs.
5. [Owned XML](../../src/tssource/infrastructure/aveva/owned_model.py),
   [snapshot naming](../../src/tssource/infrastructure/aveva/snapshot_name.py) and
   [baseline](../../src/tssource/infrastructure/aveva/baseline.py): preflight XML rejects DTDs,
   entities and ambiguous identities. Byte-preserving copies avoid changing physics.
   A fresh imported export makes `orion-initial` durable. Restore preferences include state
   values and history, and their prior settings are restored after the observed check.
6. [Reader](../../src/tssource/infrastructure/aveva/coherent_read.py) and
   [session](../../src/tssource/infrastructure/aveva/session.py): a read requires idle and
   input/specification/solve completion; actual time must remain unchanged around the batch.
   Values remain in native `kg/s`, `K`, `kPa` or `fraction` units without clipping.
7. [Artifacts](../../src/tssource/infrastructure/aveva/probe_artifacts.py) and
   [fingerprints](../../src/tssource/infrastructure/aveva/fingerprints.py): accepted completion
   metadata follows both restorations and checks of read-only assets. Code fingerprints use
   normalized newlines and relative paths; private runtime assets retain their content hashes.
   Installed library source fingerprints are distinct from the reported loaded library names.

For implemented card 03, continue through the following small modules:

1. [Profile](../../src/tssource/domain/process_source/synthetic/profile.py):
   `ReferenceProcessProfile` exposes the frozen typed channel table. `ReferenceChannel`
   binds metadata to centre, gains, tau, delay and stationary noise SD. Its bounds apply only
   to synthetic output, preserving the different physical-source contract.
2. [Dynamics](../../src/tssource/domain/process_source/synthetic/dynamics.py): pure
   `first_order`, `target`, `ou`, `advance` and `clean_values` functions keep numerical rules
   independent of draws, files and SDKs. All responses advance even if not projected.
3. [State](../../src/tssource/domain/process_source/synthetic/state.py): `SyntheticState`
   stores last emitted index, response/noise tuples and driver history. `restore_state`
   checks the existing `SourceParameter` payload rather than deserializing executable objects.
4. [Identity](../../src/tssource/domain/process_source/synthetic/identity.py): hashes profile
   and logical configuration; `process_labels` creates seed-independent private event labels.
5. [Draw port](../../src/tssource/application/signal_draws.py) and
   [adapter](../../src/tssource/infrastructure/signal_draws.py): a small Protocol describes
   addressed normals; `CounterSignalDraws` supplies them without mutable shared RNG state.
6. [Stream](../../src/tssource/application/synthetic_stream.py): `SyntheticTrajectory`
   orchestrates innovations into native states; `SyntheticSamples` projects selected channels
   in canonical profile order with original UTC/raw-time and policy metadata.
7. [Use case](../../src/tssource/application/synthetic_source.py): `GenerateSynthetic`
   validates, restores state, computes final continuation and returns the repeatable iterable.
   Bootstrap alone constructs `CounterSignalDraws` and injects it. This is dependency inversion
   with a narrow port, not a second configuration or runtime service.

For implemented card 04, read the storage boundary in this order:

1. [Capture metadata](../../src/tssource/domain/process_source/capture.py):
   `CaptureMetadata` is an immutable value object with original declarations and measured
   file identity. `validate_generation` checks complete original-source coverage, work
   limits and agreement of seed/profile or model/baseline with provenance.
2. [Grid/label rules](../../src/tssource/domain/process_source/capture_samples.py):
   `ordered_samples` validates one full selected-point instant before sorting it. It checks
   exact UTC slots, raw clock confirmation within the approved microsecond, duplicate keys,
   missing/extra rows and original metadata. `ordered_labels` validates original IDs/scope/
   timing and returns canonical event order. These are pure domain rules without file access.
3. [Cursor](../../src/tssource/domain/process_source/replay_cursor.py):
   pure hashing binds immutable content and logical configuration; position arithmetic uses
   exact integer microseconds. `validate_cursor` rejects incompatible continuations before
   storage data is exposed.
4. [Operations](../../src/tssource/application/capture.py): `WriteCapture` delegates to the
   small existing port. `ReplayCapture` reads verified native data, validates its query,
   intersects history and creates a lazy selected-value projection. It does not know paths
   or instantiate another backend. This preserves dependency inversion and interface segregation.
5. [Store facade](../../src/tssource/infrastructure/process_capture.py):
   `PrivateCaptureStore` owns the selected path and implements `CaptureStore.commit/read`.
   Bootstrap alone constructs it through `build_capture_writer`/`build_capture_replay`.
6. [JSON primitives](../../src/tssource/infrastructure/capture_json.py),
   [contract codec](../../src/tssource/infrastructure/capture_contract_codec.py),
   [request codec](../../src/tssource/infrastructure/capture_request_codec.py),
   [provenance codec](../../src/tssource/infrastructure/capture_provenance_codec.py) and
   [row codec](../../src/tssource/infrastructure/capture_rows.py): closed mappings reject
   unknown/duplicate fields, invalid enums, nonfinite values, bool-as-number and noncanonical
   UTC/JSON. JSON arrays become native immutable parameter tuples; no executable deserialization
   is supported. Point policies and nullable expectations are independently reconciled.
7. [Manifest codec](../../src/tssource/infrastructure/capture_metadata_codec.py):
   serializes canonical source metadata, fixes the two data filenames and checks the
   manifest's own identity. No filename from untrusted metadata is joined into a path.
8. [Paths](../../src/tssource/infrastructure/capture_paths.py) and
   [file staging](../../src/tssource/infrastructure/capture_files.py): all existing path
   components reject symlink/reparse redirects. Only regular bounded files may be read.
   Exclusive private staging, fsync, checked replacement and best-effort owned-temp cleanup
   are distinct from the application operation. Existing run directories are never overwritten.
9. [Writer](../../src/tssource/infrastructure/capture_writer.py): orchestrates bounded source
   consumption, staged-byte verification, separate write diagnostics and final manifest
   publication. An I/O failure cannot become a completed capture; failure evidence stays private.
   Producer failures with intervention context propagate unchanged. Private diagnostics retain
   operation, category, known state and corrective action, so an unknown mutation outcome
   cannot be replaced by a generic fresh-output retry instruction.
10. [Reader](../../src/tssource/infrastructure/capture_reader.py) and
    [read stream](../../src/tssource/infrastructure/capture_read_stream.py): check layout,
    sizes, hashes, schemas, counts and complete canonical grids before returning native data.
    `StoredSamples` checks its file version when iterated. Explicit small modules give
    serialization, integrity, path safety and operation policy different reasons to change.
    OS failures during a later lazy iteration are also mapped to handled source errors;
    the guarantee is not limited to the initial archive-verification pass.

### Card 05: from solver acknowledgements to accepted samples

Read `application/aveva_capture.py` first. `CaptureAveva` receives a small Protocol rather
than a vendor client. This is dependency inversion: the experiment describes the native
actions it needs, and infrastructure supplies them. Keeping capture separate from
`AvevaSession` avoids requiring preparation/export methods from every capture implementation
(interface segregation). Construction does not open a model. `execute` validates the whole
request first, so an unsupported slice or grid has no simulator side effect.

`infrastructure/aveva/prepared_capture.py` checks completion metadata, file identities,
ten native point bindings and the zero-second baseline. It preserves discovered units and
sorts values with their point identities. A sorted point list with unsorted values would
silently assign one channel's value to another; the explicit map prevents that error.

`CaptureSession` owns the external lifecycle. `OwnedModelAccess` binds every model operation
to a unique owned ID and bounds calls by the remaining pilot budget. `CoherentReader`
brackets a batched value read with solver-clock reads and checks solved status. A true
single-step acknowledgement does not establish that activity flags have settled: only a
busy read can be polled again, and the step itself is never blindly redispatched.
`BoundedCalls` is a decorator around the native call boundary: it gives every request only
the budget remaining before the read/pilot deadline. Six sequential requests cannot each
consume a fresh thirty seconds. The reader already performs activity/status checks, so
repeating them in a separate precheck adds remote-call cost without strengthening acceptance.
Private `progress.json` records confirmed source time every 300 simulated seconds; a
completed source changes that diagnostic to `source_complete` before archive publication.

At second 60 the use case first confirms that advance, then applies `FC1.SP` in kg/h,
confirms readback/time, and collects the post-change sample. The same sequence applies to
`TC2.SP` in C at second 120. Those are SDK assignment units; the stored kg/s and K metadata
remain unchanged. All finite physical values pass through unchanged, including excursions
outside the synthetic profile's ranges. This prevents an evaluation fixture from imposing
fabricated physics on an actual solver result.

```mermaid
stateDiagram-v2
    [*] --> Validated: Verify request and prepared identities
    Validated --> OwnedBaseline: Import and confirm restoration
    OwnedBaseline --> Collecting: Baseline sample at zero
    Collecting --> Collecting: Confirm step and due input before sample
    Collecting --> Isolated: All 3600 instants checked
    Isolated --> Published: Existing manifest-last capture writer
    Collecting --> Failed: Stall, incoherence, timeout or failed solve
    Failed --> Retained: Bounded owned stop and private diagnostics
    Published --> [*]
    Retained --> [*]
```

The graph describes application states, so it contains no tool nodes. A failed operation
has no path to publication. The one-hour fixture fits the 3,600-instant batch bound;
larger physical streaming is outside this card. The existing capture store remains responsible
for canonical bytes, row validation and manifest completion (single responsibility).

Finally read `domain/process_source/repeatability.py`. Exact keys/time/status are checked
before the fixed analog rule. Two solver runs can pass numerical repeatability while having
different content hashes. Replay instead promises exact values from one chosen accepted
capture. `capture_evidence.py` keeps elapsed time, throughput, sizes, owned IDs and raw frames
outside canonical identity. The composition root wires those pieces; tests inject native
ports and exercise the same orchestration without importing the licensed runtime.

### Card 06: invocation without hidden source changes

Read `interfaces/cli/source.py`, then the `run_source_*` functions in `bootstrap.py`, then
`application/run_process_source.py`. The CLI owns option spelling and usage exits. Bootstrap
owns environment defaults, fresh output selection, filesystem adapters and lazy source
factories. `RunProcessSource` owns validated execution and completed publication. The domain
objects continue to enforce UTC bounds, supported grids, limits, identity and native types.

```mermaid
classDiagram
    class RunProcessSource {
        execute(request, contract, capabilities, writer)
    }
    class SelectProcessSource {
        execute(request, contract, capabilities)
    }
    class WriteCapture {
        execute(result)
    }
    class SourceResult {
        samples
        labels
        provenance
        actual
    }
    RunProcessSource --> SelectProcessSource : selects one factory
    RunProcessSource --> WriteCapture : optionally publishes
    SelectProcessSource --> SourceResult : returns
```

The selector is the existing Strategy boundary. Its factory registry receives only the chosen
portable backend for these commands. `RunProcessSource` neither imports filesystem code nor
loads a vendor runtime. This preserves dependency inversion and keeps the three
responsibilities small: parse, compose, execute. No second backend is attempted after failure.
The physical command uses the existing owned probe or two-run pilot directly because their
bounded lifecycle and acceptance checks already exist.

For a new capture, `WriteCapture` consumes and validates the complete sample stream before
returning its canonical content reference. For replay, the operation consumes every returned
sample and verifies the observed count. A lazy I/O error therefore reaches the CLI before a
success summary. A short replay reports actual history and `end_of_history`; exit 0 describes
that completed available-history operation. `InvocationUsageError` distinguishes invalid
caller requests from failures of accepted operations: the CLI maps it to usage exit 2.

The summary explicitly selects metadata fields. It never serializes `SourceResult` wholesale,
which would include the private label tuple. Clean rows continue to use the existing value-only
projection; labels stay in `process-labels.jsonl`. Numerical identity excludes output paths and
execution duration. The separate `acceptance` fields describe checks actually run by the
current invocation. A portable replay of AVEVA history leaves licensed physical acceptance
`not_run`; a default skipped live test cannot change it to passed.

Capture uses `--installation` only on the physical branch. The selected SDK package and APS
installation roots identify different assets. Prepared hashes bind the proof to the required
runtime/library contents, so a relocated installation must still match. The caller supplies
the local path each time. This avoids embedding an obsolete workstation path in the proof.

`test_process_source_invocation.py` drives the real CLI and real capture files. It checks
every original day-long sample, label and policy against the completed archive, consumes
replay, and reconciles counts/history/content identity. Generator channels are compared in
canonical point-ID order within each instant because archive publication sorts them.
A fresh interpreter guards vendor imports during command help and ordinary test collection;
the full-day portable path rejects any physical adapter import. Injected physical failures
test forwarding and exit behavior and are expressly not licensed execution evidence.

To inspect the feature yourself, run the source command workflow in the component README.
Repeat a capture with an omitted output path: each attempt receives a fresh directory while
identical logical content retains the same identity. Then replay past the stored end and
compare requested versus actual history. Try omitting physical `--installation` and observe
usage exit 2 before any physical work can start.

Questions to consider: Why must a lazy stream be consumed before reporting success? Why can
two directories contain the same content hash? Which outcome should a physical-origin replay
report for a fresh licensed check? Where would automatic fallback corrupt the provenance?

## 9. Security

The [spec's STRIDE table](spec.md#security-and-threat-model) maps threats to the six smoke
checks. Model/SDK/capture hashes establish identity; strict XML/JSON validation prevents unsafe
input; row/file/time limits bound work; private truth stays separate from consumer bytes.
An owned disposable model and explicit physical selection prevent accidental operations on
originals or unrelated sessions. No licence secret, plant write or arbitrary script endpoint
is introduced. Card 02 exercises XML rejection, owned call scoping, timeout diagnostics,
read-only asset checks and actual original/session isolation. The independent G6 review
records its STRIDE inspection in [validation](validation.md#security-review); event identity
and calendar error handling still require correction before approval.

Card 04 adds fixed capture filenames, ancestor/file redirect checks, exclusive private
staging, byte/row/work limits, strict native JSON and cursor binding. Readers reject
nonregular files and changed verified file versions. The capture identity is an integrity
check, not a signature or identity provider. POSIX private creation and Windows inherited
user ACLs retain the reviewed local experimental boundary. Tests preserve sibling catalogue
bytes and reject untrusted semantic corruption even after its hashes are repaired.

## 10. How we tested it

Card 05 has two distinct kinds of evidence. `test_aveva_capture.py` checks native
orchestration, exact grid keys, input order and fixed-tolerance comparisons. Its in-memory
fake is explicitly identified as nonphysical. `test_aveva_capture_safety.py` tests changed
prepared files, incomplete metadata, wrong source clocks, forbidden setpoints, failed
steps and bounded read polling without requiring the vendor runtime. Actual portable
acceptance regressions must use permitted observations from a completed live pilot.

`integration/test_aveva_capture_live.py` is selected explicitly with trusted SDK/model paths.
It reruns the current capability proof, closes only its accepted idle owned model, and
then executes two fresh one-hour pilots. A default skip has no physical acceptance value.
The first actual capture attempt rejected a solver activity race before publication;
the remedy polls only busy read checks. The current complete acceptance outcome and paths
are recorded in [validation](validation.md), rather than inferred from a green portable suite.

The final actual test passed: two fresh one-hour runs produced 36,000 samples each in
1,537.14 and 1,544.844 seconds. The largest observed value difference was 0.0 under the
independently fixed protocol. Both captures therefore had the same canonical identity in
this experiment; the contract still promises numerical tolerance for fresh solver reruns.
An isolated Linux replay of the first actual archive returned all 36,000 rows and two
labels with the exact original sample hash and no vendor import. The permitted pilot
recordings retain real native reads and confirmations; the current-code regression never
uses a fake trajectory to establish physical acceptance.
`sdd item verify 005 05` passed all seven criteria and ten deterministic checks in isolated
Linux on its first full run, with rounded 89% total coverage. Default portable testing
still skips the two licensed tests; their actual outcomes above come from explicit host runs.

At the earlier design checkpoint document consistency, whitespace and strict documentation-site builds
passed. The full existing Windows suite also ran: 373 tests passed and 22 plant/catalogue
CLI tests failed in code unchanged from main, with `os.fchmod` unavailable in observed traces.
Windows mypy reported two matching attribute errors; a separate Linux-platform mypy check
passed. The [validation log](validation.md) records those baseline platform limits.
Those baseline checks did not establish source acceptance. At the current checkpoint all six
cards are merged and `sdd status 005` reports G5 passed; the delivery suite reports 567 passed,
two licensed skips and 89.05% coverage. Independent focused review checks and open findings
are recorded separately in [review evidence](evidence/g6-review.md).

Card 01 adds 19 passing focused checks in
[test_source_contract.py](../../tests/tssource/test_source_contract.py), marked against AC1-AC7.
They exercise default/explicit selection, validation before factory construction, raw time
conversion, periodic/exception/lab policy, honest provenance, explicit plant binding, separate
private labels and native result/continuation metadata. Representative failures cover invalid
time/grid/seed/finite parameters, unknown points, incompatible bindings, unsupported work,
sample limits and propagation without fallback. These are contract proofs, not simulator proof.
`sdd item verify 005 01` passed all ten checks in an isolated Linux Poetry environment;
total suite coverage is 94%. The dossier's G5 remains pending until its full build is ready.

The approved strategy is six focused smoke groups with representative failure cases. Real
licensed capability/pilot runs are separate from portable recorded regressions. A skipped
live test is not a pass. Synthetic checks include the required seeds and 24-hour chunk/state
comparison; the physical pilot requires two real one-hour runs with frozen tolerances.

Card 02 adds portable smoke groups for runtime availability, safe owned XML, actual recorded
channel metadata, coherent native reads, two observed restorations and failure/publication
ordering. It keeps the ineffective-revert recording as a negative regression. These records
contain factual values/status/units approved by the user, not vendor code or model files.
The real selected integration test passed against the production adapter on this workstation;
the validation log binds the final live run to its code/runtime/model fingerprints.
Default CI skips the unmarked-for-AC live function before importing the SDK. That skip is
not a physical pass. One-second proof also does not establish the later one-hour pilot.

Card 03's tests in
[test_synthetic_source.py](../../tests/tssource/test_synthetic_source.py) cover AC1-AC8.
For each frozen seed 17/29/43, they stream a full 24 hours in one-hour and six-hour partitions
and compare ordered-value fingerprints, labels, counts and reconstructed native final state.
Each path has 864,000 samples with finite, bounded values and unchanged policy metadata.
An independent analytic trajectory check covers onset, delays, overlapping commands and
removal; isolated responses also meet the five-tau threshold. Selection-order and subset
checks include an alarm whose level channel is hidden. Representative failures reject
unknown profiles/points/parameters/grids, excess work and malformed or misplaced native state
before requesting innovations. A guarded import check rejects vendor imports on the portable
path. The [validation log](validation.md) records the actual verification outcomes.

The recorded item verifier passed all ten checks on its first run with 88% total suite
coverage; the new synthetic modules have 99% branch-aware coverage. Two defensive exits
are unexercised: missing engineering bounds cannot occur in the frozen profile, and an empty
numerical prepass cannot occur after positive aligned-window validation. Neither excludes a
reachable acceptance behaviour from testing. The existing dossier 000-004 consistency
warnings remain separate from this card.

Card 04's [capture tests](../../tests/tssource/test_process_capture.py) use real private files.
One shared immutable fixture contains a full hour and ten channels. It supplies independent
byte-hash/count/order checks and exact replay comparisons across irregular partitions,
reordered selected points and reconstructed native cursors. A six-hour request returns only
one hour; a later empty intersection has no invented rows or coverage. Capture-subset tests
reject originally declared channels that were never recorded.

Negative cases include missing completion, truncated/rehashed corruption, duplicate/out-of-order
keys, wrong raw time/policy/type, nonfinite/duplicate-key JSON, oversize metadata/rows,
interrupted staging/final publication, redirects, and changes after verification. Tests deny
generator execution and vendor imports on replay. A native physical-origin contract case
preserves an out-of-range value and model/baseline hashes; it is explicitly not a live
licensed physical-capture result. Sibling consumer bytes remain identical. Linux exercises
real symlinks and 0700/0600 creation; Windows can skip the separate unmarked symlink-creation
test if host privileges prohibit it. Portable AC criteria do not rely on that skip.

The focused Linux run passed 36 checks in 31.03 seconds before the final staged-byte
corruption regression was added. The [validation log](validation.md) records final item
verification and coverage; dossier G5 still awaits all remaining cards.

Initial card 04 item verification passed AC1-AC8 and all ten checks on its first recorded run.
It included all 37 initial capture cases. Total suite coverage rounded to 89%; the new capture/replay
modules have 88% branch-aware coverage. The suite uses representative boundary failures;
it is not exhaustive fuzzing of every malformed JSON/native object combination. Production
responsibilities are split across small modules; the named acceptance file keeps its shared
one-hour fixture, all eight ACs and related failure vectors together.
Commit review added a failing regression for a one-hour generation cap inherited by a six-hour
replay query. The correction preserves original caps in the manifest and uses local replay
query limits; final recorded verification is repeated on that corrected version.
Two further review regressions reproduced a disappearing lazy input escaping as a raw OS
exception and a producer timeout losing its unknown-outcome context. Both failed before
their fixes and passed afterward. Final verification covers these three review corrections.
The corrected delivery version passed all ten checks and all 40 capture cases, with 89%
total suite coverage. Dossier G5 remains pending for cards 05/06.

## 11. Run it yourself

For the current physical-pilot exercise, open the normal licensed desktop and use the
explicit live command in the [component guide](../../src/tssource/README.md#confirmed-aveva-capture).
Inspect each run's `samples.jsonl`, separate labels and completed manifest, then inspect the
private pair report. Explain why a capture may be usable for exact replay even when a
second solver run fails the independently fixed numerical comparison. Inspect failure
diagnostics before attempting a new physical mutation; do not weaken the pilot target or
change tolerances to make the result pass.

These commands exist now and are safe ways to inspect this checkpoint:

```bash
poetry run sdd status 005
poetry run sdd item status 005
poetry run tssource --help
poetry run pytest -q tests/tssource/test_source_contract.py --no-cov
poetry run pytest -q tests/tssource/test_synthetic_source.py --no-cov
poetry run pytest -q tests/tssource/test_process_capture.py --no-cov
poetry run sdd check
```

Observe G4 and G5 passed, G6 pending and all six cards merged. Confirm that CLI help offers
`source probe`, `source capture` and `source replay`. Use a fresh private destination for
this short portable exercise:

```bash
poetry run tssource source capture --origin 2026-01-01T00:00:00Z --seconds 60 --seed 17 --out data/ts_source/005-review-exercise
poetry run tssource source replay --capture data/ts_source/005-review-exercise --seconds 21600
```

The first summary declares 600 synthetic samples. The second returns those same 600 samples
and reports `end_of_history`, because a six-hour request does not extend the recorded minute.
Compare capture identity and origin backend in the summaries; private samples and labels
remain in separate capture files. Choose a new destination if the exercise was run before.

For portable capability regressions, run:

```bash
poetry run pytest tests/tssource -k aveva --no-cov -q
```

For the actual licensed run, follow the explicit SDK/model paths and opt-in command in the
[component README](../../src/tssource/README.md#optional-aveva-capability-proof). Inspect the
printed private directory's `bindings.json` and `prepared.json`. Compare the actual clock
sequence `0, 1, 0, 1, 0` and point values; leave proprietary `.simx` files private. The extra
internal reads in the manifest confirm preparation/export and do not represent extra steps.

## 12. Pitfalls and what we would do differently

For physical capture, a successful SDK acknowledgement and a settled solved-time read are
different observations. The first live attempt demonstrated that activity flags can lag a
step acknowledgement. Bounded read polling is appropriate for that busy state; retrying the
step could advance twice. Another pitfall is treating assignment units as stored units:
15,000 kg/h and the SDK's native kg/s value represent the same physical setpoint but require
explicit unit handling. Finally, fresh solver repeatability uses the G4 tolerance; exact
replay is a separate byte-verified content guarantee.

- Counting all simulator variables as sensors overstates instrumentation. Review actual roles.
- The first XML snapshot count included a table-definition child; corrected inspection found
  two actual Process snapshots, not a ready dynamic baseline.
- A successful dispatch boolean does not establish a solved step or stopped operation.
- Exact capture replay and tolerance-based solver reruns are different promises.
- The original 50-line cap conflicted with the required template. Complete card-oriented
  contracts resolved that conflict; cosmetic annexes would not.
- The tested SDK's rename acknowledgement and client metadata did not establish the exported
  snapshot name. A verified owned export/reimport remedied that specific observed failure.
- A solved step acknowledgement can precede idle. The production probe's first run caught
  this race; an explicit idle wait now precedes the coherent read.
- A snapshot created at time zero can report no Trend history. This does not imply a failed
  state capture, nor does selected-value restoration prove universal solver serialization.
- The one-hour physical pilot has its own recorded acceptance evidence; the two short
  capability cycles alone could never establish that longer result.
- Using one mutable RNG across requested points would make selection order change values.
- Dropping hidden level/driver evaluation would make an alarm-only request a different process.
- A label repeated in every chunk inflates event counts. Emit it at logical onset while
  retaining its full interval; do not clip it separately to each execution slice.
- A hash match cannot validate a wrong schema or a partial grid. Rehashed semantic corruption
  must still fail native validation before any accepted samples reach a caller.
- A source catalogue may declare points that a capture did not select. Replay must reject
  those points instead of announcing complete counts with missing observations.
- Generator profile order and canonical storage order serve different purposes. Compare
  ordered logical rows after canonicalization, preserving native values rather than stringifying them.
- Independent review found that physical label IDs omit the experiment origin and logical
  interval. Identical reruns should keep event IDs, while interventions on different UTC
  dates must differ. The current fixed IDs do not enforce that distinction (R1).
- Calendar validation must also cover derived event timestamps. A short valid interval near
  the maximum representable date currently fails while constructing an event outside the
  requested history (R2). Check relative inclusion and clipping before adding event offsets.

## 13. Questions for the mentee

- Why does `CaptureAveva` need a smaller port than the capability preparation use case?
- What would go wrong if the sample at second 60 were collected before applying its input?
- Why can a busy read be polled while an uncertain setpoint assignment must not be repeated?
- How can two fresh solver runs pass numerical repeatability but have different capture IDs?

1. Why can synthetic success not close the physical feasibility goal?
2. What is the difference between requesting six hours and having six hours of capture history?
3. Why do lab/exception policies retain a null expected interval on a one-second evaluation grid?
4. What should happen after an SDK timeout whose mutation outcome is unknown?
5. What breaks if adding an unrelated point reseeds a synthetic trajectory, or if a changed
   replay point set silently reuses an old cursor?
6. Why is the completion manifest published last, and what does that not guarantee?
7. Which evidence distinguishes recorded regression from a newly executed physical run?
8. What would break if .NET/vendor objects became part of the source-domain contracts?
9. Why can a client-side snapshot name disagree with an exported baseline, and how do we detect it?
10. Why does the synthetic result compute numerical state before its samples are consumed,
    and what changes would make that tradeoff worth revisiting?

## 14. Glossary

| Term | Meaning |
|---|---|
| Backend | Selected implementation supplying clean process values |
| Capture | Preserved accepted values with provenance and verified history |
| Coherent batch | Values observed at the same confirmed solved simulation instant |
| Counter-addressed draw | Innovation identified by stable seed/key/index instead of shared consumption order |
| Dynamic baseline | Verified initial solver state used for physical stepping and repeatability |
| End-of-history | Requested history extends past the capture's actual available interval |
| Owned model copy | Disposable explicitly identified model under this experiment's control |
| Process label | Private explanation of a legitimate operating input/change |
| Replay | Exact reading of accepted stored values without rerunning a simulator |
| Smoke test | Small focused check of a useful path and representative failures |
| Coherent batch | Values bracketed by an unchanged actual solver instant at a paused solved state |
| Ideal measurement | A model-derived physical value with no independently simulated sensor error |
| Durable baseline | A named state that survives owned export/import and observed restoration checks |
| OU recurrence | Mean-reverting variation with declared tau and stationary standard deviation |
| Numerical prepass | Bounded calculation of final state before projecting a lazy sample stream |
