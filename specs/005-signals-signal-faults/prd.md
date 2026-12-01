# PRD · 005 · Portable process time series with optional AVEVA

> **Phase 1 · Discover**, closed by **G1 · PRD validated** (both of us approve).
> Dossier `specs/005-signals-signal-faults/` · branch `spec/005-signals-signal-faults`.
> Revised 2026-12-01 for portable generation alongside the optional AVEVA backend.
> [Lifecycle, phase 1](../../harness/lifecycle.md#phase-1-discover).

## Requirements digest

The full RT01-RT42 catalogue was considered. This dossier supplies a fictional source
contract and measured simulation fixtures; it does not complete platform capacity or
completeness verification.

| RT | What must hold | Contribution and verification |
|---|---|---|
| RT02 | A source declares owner, interface, fields, identity, time reference, limits, frequency and available history | Compare the simulator/capture contract with actual variable, time, unit and status examples before accepting a capture |
| RT17 | Completeness uses an expected denominator only when defined | Preserve periodic, exception and lab policies; distinguish output-grid samples from source arrivals |
| RT28 | Sizing declares inputs and separates measurements from projections | Record mapped counts, simulated duration, coverage, grid, file sizes and measured run time; no five-site capacity extrapolation |

RT01 remains a boundary constraint: platform acquisition reads completed fictional captures;
experiment-authoring changes affect only a disposable offline simulation. No plant, PLC, DCS
or historian endpoint is introduced. RT36 prohibits credentials in code and documents.
Existing time-core contracts (RT07/RT12), source identity (RT09), and catalogue policies remain
intact. Acquisition/recovery (RT03-RT06), quality rules (RT14), preservation/reprocessing
(RT20-RT25), throughput/scale (RT29-RT30), ML (RT33), audit (RT38) and operations (RT39-RT41)
remain later work. Experimental provenance is not a completed platform audit system.

## Problem

We need simultaneous signal changes governed by a coherent process model. A handcrafted
renderer requires invented relationships and dynamics. The user has AVEVA Process Simulation
on this Windows machine and wants it to supply physical trajectories for our experiments.

[Research and local inspection](aveva-research.md) found APS build `10.0.1.1532`, dynamic
examples, and the matching SDK ZIP with `simcentralconnect` `10.0.1`, Python.NET and documented
dynamic/variable/snapshot APIs. The binding is absent from the current Poetry environment.
Licence usability, connection, coherent sampling and repeatability remain untested. Published
APS/MCP research establishes an integration precedent, not a proven generator on this machine.

The revised need is a bounded Python-controlled AVEVA capture followed by exact replay without
the licensed desktop. Sensor faults remain separate. MCP follows a working generator; an AI
conversation must not be necessary to generate each batch or sample.

Only this machine has AVEVA. Other developer machines and CI must also be able to generate
fresh, useful process-like data without its licence, SDK or captures. Add a bounded portable
synthetic backend as well as replay. These sources serve different purposes and must declare
their provenance; a synthetic run cannot count as an AVEVA validation or a calibrated process.

## Goals and success metrics

Baseline: merged time/plant/catalogue code and the inspected APS installation; no accepted APS
capture exists here. Targets below are proposals. G4 freezes model-specific tolerances and
resource ceilings before implementation and acceptance measurements.

| Goal | Metric | Baseline | Target | How measured |
|---|---|---|---|---|
| Prove installed automation | Capability and failure report | SDK available; no project connection test | Connect, inspect variables/status/time, restore a disposable initial condition and advance Dynamics with confirmed solved states; unsupported capabilities produce a visible blocker | Licensed Windows proof recording product/SDK/runtime versions and requested versus observed operations |
| Capture coupled signals | Sensor and temporal coverage | No accepted trajectory | One existing fictional dynamic flowsheet; about ten initially mapped signals across related equipment, chosen from a reviewed sensor inventory; proposed one simulated hour at one-second output spacing | Reconcile variable/role/equipment/unit/time; require unique sample keys and requested-grid coverage or an explicit incomplete outcome |
| Generate and reproduce data without AVEVA | Portable generation, replay equality and backend-specific repeatability | No implemented portable process generator or accepted capture | On a clean supported Poetry/Compose environment without AVEVA, generate a 24-hour ten-signal synthetic fixture with identical values/labels/final state under one-hour/six-hour partitions and restored state; replay a capture exactly; compare two fresh AVEVA runs with declared tolerances | Test the portable path with no proprietary dependencies or files; compare seeded synthetic runs, replay positions and fresh solver runs separately |
| Preserve explanations and sizing context | Intervention records, policies and measured inputs | Inventory metadata only | At least two overlapping legitimate process interventions with intended/confirmed times, separate labels and model/state/mapping provenance; retain nullable expected intervals | Reconcile contract, capture and inventory; record actual counts/size/duration and failed/partial outcomes |

Within the one-hour pilot capture, compare available-data replay under one-hour/six-hour
requests and smaller partitions. A six-hour request stops at the declared capture end; it
must not tile the hour. Six hours of continuous physical history requires a longer measured
capture, not a claim inferred from this pilot.

## Users and scenarios

- **Process modeller:** selects an existing dynamic example by equipment and sensor coverage,
  reviews a disposable copy/initial condition, and approves bounded process inputs.
- **Reliability engineer:** obtains concurrent clean process responses, then compares them with
  separately injected sensor defects in the later fault dossier.
- **Acquisition implementer:** reads a mapped, versioned capture through replay without AVEVA.
- **Agent user:** later invokes the same approved operations through a minimal MCP interface.
- **Developer without AVEVA:** generates new seeded synthetic fixtures or replays a permitted
  capture, with no remote connection to the AVEVA-equipped machine.

## Scope

### In scope

- Three explicitly identified modes behind a common clean-sample boundary:

  | Mode | Purpose | Requirements | Repeatability |
  |---|---|---|---|
  | `synthetic` | Portable default for development, CI and fresh process-like fixtures | Normal open project dependencies only; no AVEVA, capture or remote service | Exact seeded values, private labels and native continuation state in the declared supported environment |
  | `aveva` | Preferred physical process experiments | Licensed Windows installation, matching SDK and reviewed model | Fresh runs meet declared tolerances; preserve accepted captures |
  | `replay` | Repeat an existing accepted trajectory | Permitted capture and its manifest; no simulator needed | Exact logical rows from the fixed capture, bounded by its history |

- The portable fallback is one small versioned reference process profile, initially about ten
  meaningful measurement/control channels. Use shared disturbances, declared gains/delays,
  first-order response, independent temporal variation and overlapping bounded process inputs.
  Separate ideal measurements, controller/setpoint/output channels and process labels. Derive
  channels from the reference process description rather than filling a tag count arbitrarily.
  This is a transparent statistical/dynamic approximation, not a replacement physics solver.
- Freeze the fallback's profile, bounds, response constants, shared/independent noise and checks
  at G4. Prove the noiseless first-order response is within 5% of the commanded change after
  five time constants, declared delays/gains hold, and noisy clean values stay in its declared
  synthetic engineering ranges. Do not inherit a universal correlation band or retune seeds.
- Synthetic seeds 17/29/43 exercise the same declared process timeline with differing noisy
  values. Stable point/purpose streams preserve existing values when read selection/order
  changes or an unrelated point is added; these are synthetic guarantees, not solver promises.
- Select the backend at run creation. Record requested/effective mode, generator/profile
  version and inputs; for replay preserve the capture's original generation backend and hash.
  Never silently change backend or combine modes mid-run. Missing/unusable AVEVA produces a
  clear unavailable/failed outcome and a suggestion to start an explicit synthetic/replay run.
- Feasibility first: verify the installed licence/session, SDK/runtime, Dynamics execution,
  time/status semantics, coherent batched reads, snapshot behaviour and bounded failure handling.
- Python script/application operations using the vendor SDK against an owned fictional model
  copy. Never run shipped examples unchanged: some mutate/import models and close all sessions.
- Select by process/instrument coverage, not example name. Shortlist installed C1 detailed
  engineering and G2 deethanizer examples; inventory the model before choosing. The user accepts
  one flowsheet and about ten initially mapped signals if its sensors credibly represent it.
- Inventory physical state variables separately from ideal measurement channels, controller
  PV/SP/output, actuators and analyzers. Record counts by equipment and role. Exposing a stream
  property as an ideal measurement is a declared modelling choice, not proof of a transmitter.
- Baseline and at least two overlapping bounded interventions supported by the model, such as
  feed and controller-setpoint changes. Record requested and confirmed application times and
  separate private process labels. Do not derive these from future sensor-fault truth.
- Capture raw simulation elapsed time/unit, explicit UTC experiment origin, mapped ID,
  value/unit/type and step validity. Distinguish integration step from output spacing;
  accept only solved, time-consistent batches. This is a private generator artifact, not
  consumer event publication or historian compression.
- Exact replay through a simulator-independent callable boundary. Numerical solver reruns
  have a separate repeatability protocol. CI uses authorised replay fixtures without AVEVA;
  fake adapters alone cannot prove the installed backend works.
- Preserve existing plant/catalogue bytes and policies. Use reviewed identity/unit mappings
  for a justified subset or an explicit simulation namespace; never guess asset associations.
  Future faults consume this clean-source boundary.

### Out of scope

- MCP implementation in the first delivery: the user selected Python first. Future scenario
  work can expose bounded operations after the generator works.
- Autonomous flowsheet synthesis, arbitrary script/evaluation tools, unrestricted model edits,
  live historian integration, plant control and remote simulation hosting.
- Reimplementing AVEVA physics or restoring every former equipment-specific renderer feature.
  The fallback supplies one bounded reference profile, not the whole previously proposed
  renderer. Synthetic range bounds do not apply to AVEVA output; legitimate physical excursions
  must not be clipped to satisfy a fallback assumption. No backend-equivalence claim is made.
- New external simulators, remote AVEVA sharing, automatic backend failover, and replicas of
  the complete five-site plant. Consider another open physics engine only in separately
  researched and approved work if the bounded fallback is insufficient.
- Claiming the five-site/approximately 2,050-point plant is physically simulated by one example,
  duplicating trajectories across tag IDs, unmeasured speed claims or real-plant calibration.
- Sensor noise/defects, calibration reset and schedules remain in proposed 006. YAML scenario
  language, importance-ranked evidence and optional MCP remain in proposed 007 with independent
  approvals. The split remains; the clean-source implementation changes.
- Acquisition event files/IDs, arrival scheduling, durable acquisition checkpoints, broad leak
  guards, quality scoring, capacity spreadsheets and platform deployment changes.

## Constraints and assumptions

- Python remains Poetry-managed with clean architecture. Keep proprietary SDK packages/assets
  outside Git; G4 defines an authorised reproducible dependency arrangement. Do not install a
  community MCP server or change interpreter simply to follow its setup instructions.
- AVEVA integration dependencies are optional and isolated. Importing the package, running
  portable commands and collecting the normal test suite must not import or probe the vendor
  runtime. CI tests both fresh synthetic generation and replay from permitted fixtures;
  neither mocks nor a fallback pass substitutes for the separately reported live AVEVA proof.
- One request selects one backend. Validate supported capabilities, point identities, units,
  time grid and intervention vocabulary before execution. An unsupported operation fails
  explicitly; a common interface must not promise native solver state or identical physics.
- APS is an external licensed Windows desktop application, not a Linux Compose service. The
  proposed host-side authoring script drives that external tool; platform consumers remain
  in Compose and read completed captures. Review this boundary at G3/G4. A persistent host
  platform service needs policy review before implementation; no silent runtime exception.
- Never read/modify licence files, keys or secrets. Establish usable entitlement through normal
  authorised application/API use. Do not assume headless use, unattended licensing, arbitrary
  concurrency, or redistribution rights for vendor examples and generated outputs.
- Use a disposable fictional model with allowlisted inputs and bounded execution. Preserve
  originals and unrelated open sessions. Initially own one execution at a time; timeout does
  not authorise blind retry of a mutation whose completion is unknown.
- Simulated elapsed time, solver step, output spacing and wall time differ. Do not timestamp
  samples from polling time, silently interpolate unsupported grids, or count stalled reads
  as new samples. Dispatch acknowledgement does not establish completion.
- AVEVA fresh-run repeatability depends on model/libraries, initial condition, solver settings, API
  build and actual intervention times. A Python seed does not control these. Exact equality
  applies to replay of one completed capture and seeded synthetic runs in their declared
  environment; AVEVA reruns use independently specified tolerances.
- Verify snapshot state coverage; do not promise native Python serialization of solver state.
  Model changes may affect all variables. Read selection must not mutate the model or replay.
- Preserve nullable expected intervals for exception/lab points; evaluating an analyzer at a
  grid does not create a lab-result schedule or a completeness denominator.
- Report failed/partial runs explicitly; never replace unsupported/nonconverged samples with
  fabricated values. Software-test stubs must be identified as stubs.
- Build one approved card per branch after G4. Keep the execution specification concise and
  complete, organized by backlog card; include only the contracts, decisions and focused
  validation needed to implement safely. Split on a distinct deliverable or dependency,
  rather than an arbitrary document line count.

## Risks and open questions

| Risk or question | Impact | Mitigation or owner |
|---|---|---|
| SDK is present but entitlement/runtime is unproven | No working automated source | Mentee proves connection and dynamic capture first; mentor resolves entitlement through normal product use |
| Many variables but poor instrument coverage | Tag counts misrepresent realism | Mentor reviews the instrument inventory; mentee measures coverage before model selection |
| Adaptive stepping, asynchronous work or rollback is misread | Duplicated/misaligned samples appear complete | Mentee verifies actual time, solved state and coherent batches; G4 fixes rejection/timeout rules |
| Snapshot omits relevant dynamic state | Reruns differ for unrecorded reasons | Mentee measures two runs and records state limits; mentor reviews tolerances before acceptance |
| One-hour/one-second pilot is unsupported or costly | Unbounded work or false performance claims | Mentee measures supported cadence/speed; review target changes before altering criteria |
| Host automation becomes an unmanaged platform service | Runtime policy conflict | Mentor reviews the external-authoring boundary at G3/G4 |
| Example/model/output rights restrict distribution | Fixtures cannot be stored in CI | Mentor confirms rights; keep proprietary assets external and use permitted replay fixtures |
| Former artifacts are mistaken for current scope | Obsolete numerical contracts get implemented | Renew G1, then revise backlog and approach in order; preserve the research/migration history |
| Fallback output is mistaken for physical simulation or silently replaces a failed AVEVA run | Experiments draw invalid conclusions | Mentee tests explicit backend selection and provenance; mentor reviews distinct acceptance reports |
| Optional vendor imports leak into the common package | Other machines cannot generate or test | Mentee verifies synthetic/replay paths in an environment with no vendor package, assets or installation |
| Supporting two generators expands the dossier again | Review and implementation lose focus | Mentor limits synthetic scope to the ten-channel reference profile; split execution work before G4 if the retained 50-line cap cannot express it clearly |

## Review notes (optional)
