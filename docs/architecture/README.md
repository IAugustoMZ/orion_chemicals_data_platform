# Architecture

What exists today, how it is organised, and the shape of the platform it is meant to build. The
container-level view of what runs is in [deployment.md](deployment.md); every *why* is an ADR in
[decisions/](decisions/README.md).

## 1. The repository today: harness and source foundations

Dossier 000 built the spec-driven development harness. The time-series source now includes
benchmark, civil-time, plant and catalogue foundations. Further platform features arrive
through their own dossiers, starting from the requirements.

```mermaid
flowchart LR
    WE["👥 Mentor + mentee<br/>decide every human gate"]
    subgraph agents["Coding agents (tool-agnostic)"]
        CC["<img src='https://cdn.simpleicons.org/claude/D97757' width='28' height='28'/><br/>Claude Code"]
        CU["<img src='https://cdn.simpleicons.org/cursor/000000' width='28' height='28'/><br/>Cursor"]
        CX["<img src='https://cdn.jsdelivr.net/npm/simple-icons@13.21.0/icons/openai.svg' width='28' height='28'/><br/>Codex"]
        CP["<img src='https://cdn.simpleicons.org/githubcopilot/000000' width='28' height='28'/><br/>GitHub Copilot"]
        GE["<img src='https://cdn.simpleicons.org/googlegemini/8E75B2' width='28' height='28'/><br/>Gemini CLI"]
    end
    subgraph guides["Canonical guides"]
        AG["AGENTS.md<br/>constitution · lifecycle · gates"]
        SK["Agent Skills<br/>.agents/skills/"]
        RO["Roles + templates<br/>harness/"]
    end
    subgraph knowledge["Governed context"]
        RQ[("Requirements<br/>RT01-RT42 catalogue")]
        SP[("Dossiers<br/>specs/NNN-slug/")]
        AD[("ADRs + architecture<br/>docs/architecture/")]
    end
    subgraph sensors["Enforcement (local + CI, ADR-0024)"]
        SDD["<img src='https://cdn.simpleicons.org/python/3776AB' width='28' height='28'/><br/>sdd CLI (Python, Typer)<br/>gates · approvals · verify · check · sync"]
        PC["<img src='https://cdn.simpleicons.org/precommit/FAB040' width='28' height='28'/><br/>pre-commit<br/>guard · ruff · mypy · pytest · sdd check"]
        HK["Agent guard<br/>PreToolUse hook"]
        GT["<img src='https://cdn.simpleicons.org/git/F05032' width='28' height='28'/><br/>Git<br/>branch spec/NNN-slug"]
    end
    subgraph runtime["Local runtime (ADR-0006)"]
        DC["<img src='https://cdn.simpleicons.org/docker/2496ED' width='28' height='28'/><br/>Docker Compose<br/>project orion"]
        MK["<img src='https://cdn.simpleicons.org/materialformkdocs/526CFE' width='28' height='28'/><br/>MkDocs site<br/>127.0.0.1:8000"]
    end
    PO["<img src='https://cdn.simpleicons.org/poetry/60A5FA' width='28' height='28'/><br/>Poetry<br/>one environment, groups dev · docs"]

    agents -->|read first| guides
    agents -->|read| knowledge
    agents -->|write artifacts, code| SP
    agents -->|run| SDD
    HK -.->|blocks approvals, bypasses, secrets| agents
    WE -->|sdd approve at a terminal| SDD
    SDD -->|evaluates and records evidence| SP
    SDD -->|validates citations| RQ
    PC -->|on every commit| GT
    PC --> SDD
    PO -->|runs| SDD
    PO -->|runs| PC
    DC --> MK
    MK -->|publishes| knowledge
```

- **Guides** are what agents read before acting; **sensors** check what they produced; **we**
  decide. The full mechanism is in [harness/how-it-works.md](../../harness/how-it-works.md).
- The `sdd` CLI reads and writes plain files (YAML and Markdown) and calls git; it has no
  server or database. The `tssource` package supplies source foundations and generation tools.
- Compose runs the documentation site and the optional `tssource` service.

## 2. Module map of `tools/`

```mermaid
flowchart TB
    subgraph sdd["tools/sdd: clean architecture (ADR-0007)"]
        direction TB
        IF["interfaces/cli<br/>app.py (Typer commands) · presenters.py"]
        BO["bootstrap.py<br/>composition root"]
        subgraph infra["infrastructure: adapters"]
            I1["yaml_dossier_repository · dossier_mapper"]
            I2["yaml_reference_data<br/>catalogue · team · checks · logos"]
            I3["<img src='https://cdn.simpleicons.org/git/F05032' width='20' height='20'/><br/>git · git_workspace · file_document_store"]
            I4["subprocess_check_runner · terminal_confirmation<br/>file_template_library · system_clock"]
        end
        subgraph app["application"]
            UC["use_cases<br/>create · evaluate · approve · verify<br/>guard_commit · check_harness · lint_docs · sync_generated"]
            SC["scaffold_artifacts.py<br/>ScaffoldArtifacts: renders and adds a gate's files (ADR-0018)"]
            PT["ports (Protocols)<br/>dossiers · reference_data · environment · documents"]
            DR["doc_rules (strategies)<br/>diagram types · logos · links · ADRs"]
            GN["generators (strategies)<br/>status · traceability · adapters"]
            EV["evidence.py"]
        end
        subgraph dom["domain: pure, standard library only"]
            D1["gates · gate_status · dossier · approval"]
            D2["team · requirement · quality · governance"]
            D3["digest · readiness · findings · errors"]
        end
        IF --> BO --> infra --> app --> dom
    end
    AH["tools/agent_hooks/agent_guard.py<br/>standard library only, run by the hook"]
```

| Package | Responsibility | Depends on |
|---|---|---|
| `sdd.domain` | the lifecycle's concepts and rules: gates, states, approvals, digests, readiness, governance | standard library |
| `sdd.application` | use cases; ports; documentation rules and generators as strategies | `domain` |
| `sdd.infrastructure` | YAML, Markdown files, git, subprocesses, the terminal, the clock | `application`, `domain`, PyYAML |
| `sdd.bootstrap` | builds adapters and wires use cases | all of the above |
| `sdd.interfaces.cli` | the `sdd` commands (Typer); maps errors to exit codes | `bootstrap`, `application`, `domain` |
| `agent_hooks` | the PreToolUse guard for coding agents | standard library |

The class-by-class explanation, with every decision justified, is the
[teaching guide of dossier 000](../../specs/000-sdd-harness/teaching-guide.md).

## 3. What we keep from the reference platform

## 3.1 Time-source civil-time core

`src/tssource/` follows the same inward dependency rule. The pure `domain/time` value objects
model site identity, timestamp metadata, UTC candidates and offsets, three event times,
and clock faults. `ResolveTimeTable` uses the bidirectional `ZoneResolver` port to produce the
CLI table. `TimestampCodec` delegates syntax, offset range and precision checks to the domain
and uses the same port for offset-free forms. Bootstrap supplies the adapter for each use case.

```mermaid
flowchart LR
    CLI["time-table"] --> Table["ResolveTimeTable"]
    Codec["TimestampCodec"] --> Forms["Domain timestamp forms"]
    Table --> Resolver["ZoneResolver port"]
    Codec --> Resolver
    Adapter["<img src='https://cdn.simpleicons.org/python/3776AB' width='32' height='32'/><br/>Python zoneinfo adapter"] -. implements .-> Resolver
    Adapter --> Rules["Declared IANA zone or fixed offset"]
```

The adapter applies the declared rule in both directions. The CLI validates the date and completes
all rows before writing stdout. The codec retains the raw value and explicit resolution for
in-process consumers. See the [command examples](../../src/tssource/README.md) and
[exact conversion decision](decisions/0030-preserve-exact-timestamps-and-declared-site-rules.md).

## 3.2 Private plant inventory

The `plant build` handler in `interfaces/cli/app.py` selects the settings and seed.
The composition root supplies `application/plant.py` with the builder from `domain/plant`
and the file adapter from `infrastructure/plant_json.py`. The existing import contracts
govern both paths. See the [private plant decision](decisions/0031-separate-the-consumer-catalogue-from-plant-truth.md).

```mermaid
sequenceDiagram
    actor Operator
    participant Command as "plant build"
    participant UseCase as "BuildPlant"
    participant Builder as "PlantBuilder"
    participant Writer as "PlantJsonWriter"
    Operator->>Command: Seed and destination
    Command->>UseCase: Execute with effective settings
    UseCase->>Builder: Build and validate seeded topology
    Builder-->>UseCase: Plant and inventory
    UseCase->>Writer: Write private fixture
    alt Publication succeeds
        Writer-->>UseCase: Path after replacement
        UseCase-->>Command: Path
        Command-->>Operator: Path on stdout
    else Write fails
        Writer-->>Command: Handled write error via use case
        Command-->>Operator: Diagnostic on stderr and exit 1
    end
```

The builder has no file access. The writer stages JSON beside the target and returns the path
only after replacement. The CLI prints that path or the handled error.

```mermaid
erDiagram
    SITE ||--|{ AREA : contains
    SITE ||--|{ INVENTORY_COUNT : summarizes
    AREA ||--|{ EQUIPMENT : contains
    AREA ||--o{ CONTROL_LOOP : contains
    AREA ||--|| DRIVER : holds
    DRIVER ||--|{ EQUIPMENT : influences
    EQUIPMENT ||--|{ INSTRUMENT : holds
    EQUIPMENT ||--o{ STREAM : supplies
    EQUIPMENT ||--o{ STREAM : receives
    CONTROL_LOOP o|--|{ INSTRUMENT : references
```

Each loop references a measurement, controller and final element in its area. The area driver is
shared across equipment, and a stream links distinct units. Inventory rows group instruments by
site and scan class.

## 3.3 Source tag catalogue

The `domain/naming` package resolves plant relationships, parses canonical names, allocates
source spellings, and projects each instrument into a current record and a private reference.
Bootstrap wires the draw port to `infrastructure/naming_draws.py`. Domains for name allocation,
descriptors, units, and hold-out each receive an independent child seed.

```mermaid
flowchart LR
    Plant["Private plant"] --> Builder["CatalogueBuilder"]
    Builder --> Resolver["Point resolution and canonical names"]
    Resolver --> Allocation["Source-scoped spelling allocation"]
    Allocation --> Current["Consumer tags"]
    Allocation --> Reference["Private references"]
    Builder --> Port["DrawSource"]
    Adapter["<img src='https://cdn.simpleicons.org/numpy/013243' width='32' height='32'/><br/>NumPy child seed adapter"] -. implements .-> Port
```

The resolver joins a point to its equipment, area, and site by plant ID. Allocation reserves
current keys and historical aliases per source. The builder emits both row sets from the same
resolved point and spelling. The reference carries the canonical name and evaluation labels.
See the [version 1 naming convention](tag-naming-convention.md).

```mermaid
erDiagram
    INSTRUMENT ||--|| REFERENCE_TAG : identified_by
    CONTROL_LOOP o|--o{ REFERENCE_TAG : contains_role_for
    CONSUMER_TAG ||--|| REFERENCE_TAG : matches_by_site_and_original_name
```

Only explicit membership in a measurement, controller, or actuator role supplies a loop link.
The consumer can join to the reference by source and original name when authorized to access it.

`application/catalogue.py` owns the `BuildCatalogue` use case and `CatalogueWriter` port.
Bootstrap supplies the plant builder, seeded catalogue builder and
`infrastructure/catalogue_parquet.py` adapter. The CLI in `interfaces/cli/app.py` resolves the
same options as `plant build`.

```mermaid
sequenceDiagram
    participant Command as "catalog build"
    participant Build as "BuildCatalogue"
    participant Writer as "CatalogueParquetWriter"
    Command->>Build: Build at the effective seed
    Build->>Writer: Publish the paired snapshot
    Writer->>Writer: Validate keys and stage both files
    Writer->>Writer: Check staged schemas and row counts
    Writer->>Writer: Replace catalogue then reference
    Writer-->>Build: Consumer and reference paths
    Build-->>Command: Print both paths and exit 0
```

The writer uses an explicit consumer allowlist and an independent reference schema. Both
carry version 1 metadata. Each staged file sits beside its target so replacement is local
to that filesystem. Staging and replacement errors report the operation and filename. If the
second replacement fails, the CLI reports a publication error and the
operator reruns with the intended seed before handing off the pair.
[ADR-0031](decisions/0031-separate-the-consumer-catalogue-from-plant-truth.md)

## 3.4 Process-source contracts

Card 01 implements `domain/process_source/` using only the standard library. Existing
import-linter contracts cover these modules without configuration changes.

| Modules | Responsibility |
|---|---|
| `model`, `errors`, `validation` | Backend/operation/status enums and strict native checks |
| `time`, `point`, `mapping` | Elapsed-to-UTC mapping, channels and explicit plant binding |
| `inputs`, `request`, `capabilities`, `contract` | Immutable inputs, supported work and source declarations |
| `observation`, `provenance`, `result` | Clean values, private labels, backend identity and native continuation |
| `synthetic/profile`, `synthetic/dynamics` | Frozen ten-channel table, exact delayed responses, OU variation and typed clean outputs |
| `synthetic/state`, `synthetic/identity` | Bounded native numerical history, profile/configuration hashes and separate logical event labels |
| `application/process_source.py` | Small `ProcessSource` and `CaptureStore` Protocol ports |
| `application/source_selection.py` | Validate first, construct one supplied factory, preserve adapter failures |
| `application/run_process_source.py` | Consume selected results, publish completed captures and project safe source summaries |
| `interfaces/cli/source.py` | Parse source probe/capture/replay options and map usage/runtime failures to exits 2/1 |
| `capture`, `capture_samples`, `replay_cursor` | Native completed metadata, complete grid/label checks and logical cursor binding |
| `application/capture.py` | `WriteCapture` and `ReplayCapture` orchestrate the existing native storage port |
| `infrastructure/process_capture`, `capture_writer`, `capture_reader` | Store facade, fresh publication and full read validation |
| `infrastructure/capture_files`, `capture_paths`, `capture_read_stream` | Private staging, fixed safe paths and checked bounded row streams |
| `infrastructure/capture_json`, `capture_*_codec`, `capture_rows` | Strict canonical JSON and explicit native source/row mappings |
| `application/aveva_capture` | Frozen physical schedule and capture-specific native session port |
| `domain/process_source/repeatability` | Exact physical keys/status and frozen analog rerun comparison |
| `infrastructure/aveva/prepared_capture`, `capture_session`, `capture_evidence` | Verified prepared inputs, owned pilot execution and separate measured diagnostics |
| `infrastructure/aveva/bounded_calls` | Remaining-budget decorator for every coherent-read request |

Card 03 adds `application/synthetic_source.py` (`GenerateSynthetic`),
`application/synthetic_stream.py` (bounded reconstruction/projection) and the
`application/signal_draws.py` Protocol. Bootstrap's `build_synthetic_source()` injects
`infrastructure/signal_draws.py` (`CounterSignalDraws`), a standard-library SHA-256/Box-Muller
adapter independent of catalogue randomness. Existing layer contracts cover these modules.

```mermaid
flowchart LR
    B["Bootstrap factory"] --> G["GenerateSynthetic"]
    G --> P["Frozen profile and pure dynamics"]
    G --> S["Native immutable numerical state"]
    G --> D["SignalDraws port"]
    A["CounterSignalDraws"] -.-> D
    G --> V["Canonical clean-value stream"]
    G --> L["Separate private onset labels"]
```

The draw adapter receives absolute indices and stable channel identities. Dynamics evaluate
all hidden dependencies; projection selects outputs in profile order. A numerical prepass
produces final continuation, then the lazy stream repeats that trajectory with one instant
in memory. State carries eight responses/noises and at most 21 shared-driver values.
The profile declares generated history, retaining lab/exception null intervals despite its
one-second evaluation grid. [ADR-0041](decisions/0041-stream-synthetic-values-from-native-state.md)

```mermaid
sequenceDiagram
    participant Caller
    participant Selection as "SelectProcessSource"
    participant Rules as "validate_request"
    participant Factory as "Bootstrap-supplied factory"
    participant Source as "ProcessSource"
    Caller->>Selection: Request, contract and capabilities
    Selection->>Rules: Check identity, time, limits and support
    Rules-->>Selection: Valid or SourceError
    Selection->>Factory: Construct selected backend after validation
    Factory-->>Selection: One source
    Selection->>Source: Execute with explicit continuation
    Source-->>Caller: Native result or original error
```

Factory construction occurs only after validation succeeds. Selection never catches a source
failure to try another backend. Card 06 wires source probe/capture/replay commands through
bootstrap. `RunProcessSource` consumes or publishes results before projecting safe metadata;
only the explicit licensed branch calls the AVEVA operations. Samples retain original scan
policies even on a dense grid.

```mermaid
sequenceDiagram
    actor Caller as "Command caller"
    participant CLI as "Source command"
    participant Wiring as "Bootstrap"
    participant Run as "RunProcessSource"
    participant Adapter as "Selected source"
    participant Store as "Private capture store"
    Caller->>CLI: Operation and explicit options
    CLI->>CLI: Validate typed options and combinations
    CLI->>Wiring: Construct selected invocation
    Wiring->>Run: Native request and lazy source factory
    Run->>Adapter: Execute validated request
    Adapter-->>Run: Native stream and separate labels
    opt New capture
        Run->>Store: Verify and publish completed archive
    end
    Run-->>CLI: Consumed counts, identity and actual coverage
    CLI-->>Caller: Safe JSON or handled diagnostic
```

Participants are code responsibilities. The diagram describes the shared portable path;
physical probe and pilot commands call their existing bounded workstation operations directly.
Only a completed actual licensed operation marks physical acceptance passed. Portable replay,
including physical-origin data, leaves that outcome `not_run`.

```mermaid
erDiagram
    SOURCE_CONTRACT ||--|{ SOURCE_POINT : declares
    SOURCE_REQUEST ||--|| SOURCE_INPUTS : selects_backend_specific
    SOURCE_RESULT ||--|| SOURCE_PROVENANCE : identifies
    SOURCE_RESULT ||--o{ CLEAN_SAMPLE : streams
    SOURCE_RESULT ||--o{ PROCESS_LABEL : keeps_private
    SOURCE_RESULT ||--o| SOURCE_CONTINUATION : resumes_with
    SOURCE_POINT ||--o{ CLEAN_SAMPLE : describes
```

Samples carry typed values and source instants; process labels stay in a separate private
collection. Replay provenance retains the generation backend. Results declare actual coverage
separately from requested windows; future capture adapters must reconcile consumed rows.
See the [component contract](../../src/tssource/README.md#process-source-contracts).

### 3.4.1 Optional licensed capability proof

Card 02 adds a native `AvevaSession` Protocol and `InspectAveva` operation. Only the explicit
bootstrap invocation constructs the optional SDK boundary. Normal imports remain portable.

| Modules | Responsibility |
|---|---|
| `domain/process_source/aveva_capability` | Native frames, confirmed step and restoration tolerances |
| `application/aveva_capabilities` | Require two verified step/restoration cycles before accepted export |
| `infrastructure/aveva/runtime`, `runtime_identity`, `boundary` | Trusted optional SDK/netfx loading, versions, bounded tasks and native JSON conversion |
| `model_access`, `initialization`, `inventory` | Owned target/deadline, reviewed unchanged-value confirmations, actual channel units/types |
| `owned_model`, `snapshot_name`, `baseline` | Safe private copies, durable baseline name and measured state restoration |
| `coherent_read`, `native_values` | Validate paused solved batches against actual time/status and native types |
| `session`, `probe_artifacts`, `fingerprints` | Lifecycle, isolation checks, accepted private metadata and input/code fingerprints |

```mermaid
flowchart LR
    B["Explicit bootstrap invocation"] --> U["InspectAveva<br/>native application port"]
    U --> S["SdkSession<br/>owned lifecycle"]
    S --> P["<img src='https://cdn.simpleicons.org/python/3776AB' width='28' height='28'/><br/>Python SDK boundary"]
    P --> A["<img src='https://www.aveva.com/content/dam/aveva/images/logos/aveva/header-logo.svg' width='64' height='28'/><br/>AVEVA<br/>licensed Windows host"]
    S --> F["Private prepared model<br/>bindings and completion metadata"]
```

The application sees native frames rather than .NET objects. The lifecycle confirms the owned
identity before writes, preserves the original model, and closes only its exported preparation
copy before importing the execution copy. Snapshot preferences are verified and restored.
`prepared.json` is written only after two actual restorations and isolation checks.
[ADR-0040](decisions/0040-verify-durable-owned-dynamic-baselines.md)

### 3.4.2 Private capture and replay

Card 04 implements private capture and replay without adding a service or dependency.
Bootstrap wires `build_capture_writer(output)` and `build_capture_replay(capture)` to
`PrivateCaptureStore`. The application sees native metadata/rows, never a filesystem path.

```mermaid
flowchart LR
    S["Native source result"] --> W["WriteCapture"]
    W --> P["PrivateCaptureStore"]
    P --> D["Validate and stage canonical data"]
    D --> M["Completed manifest published last"]
    R["ReplayCapture"] --> P
    P --> V["Verify bytes, schema, grids and file versions"]
    V --> O["Exact native sample projection"]
    R --> C["Continuation bound to capture and selection"]
```

The writer canonicalizes a single complete instant at a time. The reader verifies every
referenced data byte and row before returning a lazy sample iterable; a later iteration
checks that it still opens the same regular file version. Replay returns recorded points
only, preserves original provenance/policies/labels, and reports the actual intersection.
The diagrams below describe metadata relationships rather than database tables.

```mermaid
erDiagram
    CAPTURE_METADATA ||--|| SOURCE_CONTRACT : preserves
    CAPTURE_METADATA ||--|| ORIGINAL_REQUEST : describes
    CAPTURE_METADATA ||--|| SOURCE_PROVENANCE : identifies
    CAPTURE_METADATA ||--|{ SAMPLE_ROW : verifies
    CAPTURE_METADATA ||--o{ PROCESS_LABEL : keeps_separate
    CAPTURE_METADATA ||--o{ REPLAY_CURSOR : binds
    CAPTURE_METADATA ||--o| EXECUTION_DIAGNOSTIC : excludes_from_identity
```

`execution.json` is excluded from canonical identity. Manifests and process-label metadata
have the approved metadata byte cap; full sample data remains streamed under the archive
cap. Fixed filenames, private creation and path checks protect the local truth boundary.
[ADR-0042](decisions/0042-verify-captures-before-streaming-replay.md)

### 3.4.3 Confirmed physical capture

Card 05 adds the explicit workstation operation `run_aveva_capture`. Bootstrap wires
`CaptureAveva` to `CaptureSession`; the application receives verified native metadata and
frames through `AvevaCaptureSession`. Existing import contracts cover the new modules.
The capability probe now closes its confirmed idle owned execution after preserving the
accepted export, allowing subsequent isolated baseline restoration.

```mermaid
sequenceDiagram
    participant U as CaptureAveva
    participant S as CaptureSession
    participant W as WriteCapture
    U->>S: Import and verify fresh prepared baseline
    loop Seconds 0 through 3599
        U->>S: Advance when due and confirm solved frame
        opt Approved input at second 60 or 120
            U->>S: Assign explicit units and confirm readback/time
            U->>S: Read the post-change solved frame
        end
        S-->>U: Native frame at exact solver instant
    end
    U->>S: Check isolation and close only owned idle success
    U->>W: Publish complete native result
```

The first grid frame is the verified baseline. Inputs are applied only after confirming
the preceding advance, and that boundary's published frame follows the confirmed change.
Each run has its own accepted capture; the pair's numerical comparison is a private
measurement report. See [ADR-0043](decisions/0043-confirm-physical-capture-before-publication.md).

## 3.5 Reference platform practices

The approved [005 process-source design](../../specs/005-signals-signal-faults/spec.md) adds
a source domain and small application ports. The optional vendor-session capability proof is
implemented in card 02; card 05 implements full-hour physical capture with separate live proof.
Portable generation and replay do not count as physical success. See the design's diagrams and
[teaching guide](../../specs/005-signals-signal-faults/teaching-guide.md).

The industrial data platform we studied (Kairon) contributes its *high-level architecture*, not
its technology choices:

| Reference practice | Kept as |
|---|---|
| Many small packages, each in `domain / application / infrastructure / interfaces` with one `bootstrap.py` | [principles.md](../../harness/principles.md) §1, enforced by import-linter |
| A `harness/` folder of standing rules, pointed to by the agent file | `harness/`, `AGENTS.md` |
| An upkeep matrix and a review of the whole branch before each commit | [architecture-upkeep.md](../../harness/architecture-upkeep.md), skill `commit-review` |
| ADRs for every decision, numbered, never deleted | [decisions/](decisions/README.md) |
| The README as a product page; architecture with official logos under `docs/architecture/` | [documentation standard](../../harness/documentation-standard.md) |
| Services reach the database through views and routines, as roles with no table privilege | [security.md](../../harness/security.md) §3 |
| One Poetry project with a dependency group per component; one Dockerfile per image | ADR-0005, `docker/` |
| Kubernetes (kind + Helm) | **replaced by Docker Compose** (ADR-0006) |

## 4. Where the platform is heading (candidates, not decisions)

The requirements describe a data platform for industrial sources. The picture below groups them
into the usual building blocks with *candidate* technologies; every box becomes real only through
a feature dossier and an ADR, and any candidate can lose to an alternative there.

```mermaid
flowchart LR
    SRC["Industrial sources<br/>historian · maintenance · documents<br/>read-only (RT01)"]
    subgraph ingest["Ingestion (RT01-RT08)"]
        CON["Source contracts<br/>owner · fields · limits (RT02)"]
        EXT["<img src='https://cdn.simpleicons.org/python/3776AB' width='28' height='28'/><br/>Extractors (Python)<br/>checkpoints · retries · 3 timestamps"]
    end
    subgraph preserve["Preservation (RT20-RT27)"]
        RAW[("<img src='https://cdn.simpleicons.org/minio/C72E49' width='28' height='28'/><br/>Raw zone (MinIO candidate)<br/>immutable, integrity hash")]
    end
    subgraph model["Identity, model, quality (RT09-RT19)"]
        CAT[("<img src='https://cdn.simpleicons.org/postgresql/4169E1' width='28' height='28'/><br/>Catalog (PostgreSQL candidate)<br/>source+code identity · rules · audit")]
        PUB[("<img src='https://cdn.simpleicons.org/apacheparquet/50ABF1' width='28' height='28'/><br/>Published datasets (Parquet candidate)<br/>declared grain · versions")]
    end
    subgraph serve["Consumption (RT31-RT34)"]
        API["<img src='https://cdn.simpleicons.org/fastapi/009688' width='28' height='28'/><br/>Query API (FastAPI candidate)<br/>versioned OpenAPI contract"]
    end
    subgraph ops["Operations (RT35-RT42)"]
        OBS["<img src='https://cdn.simpleicons.org/opentelemetry/425CC7' width='28' height='28'/><br/>OpenTelemetry (candidate)<br/>loads · delays · failures"]
    end
    SRC --> CON --> EXT --> RAW --> CAT
    RAW --> PUB
    CAT --> PUB --> API
    EXT -.-> OBS
    API -.-> OBS
```

The order of the first dossiers should follow the catalogue's priorities: access (RT01),
identity (RT09), time (RT12), reconstruction (RT20-RT25), scale (RT28-RT29), value (RT34) and
load observability (RT39).
