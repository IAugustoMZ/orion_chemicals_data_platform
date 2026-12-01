# AVEVA-backed time-series generation: feasibility research

Research date: 2026-12-01. Read-only inspection and primary-source research; no simulator
session was opened, model changed, SDK installed or third-party server executed.

Subsequent scope update: only this workstation has AVEVA. The [current PRD](prd.md) also
proposes a portable seeded synthetic reference process, with explicit source provenance;
replay remains a separate option. This update changes portability policy, not the verified
AVEVA capabilities or unproven live-integration status recorded below.

## Finding and recommendation

Yes: the installed AVEVA Process Simulation has a matching scripting toolkit with Python
bindings and dynamic execution APIs. Recommend an ordinary Python automation adapter first,
capturing simulator-derived physical trajectories for deterministic replay. A thin MCP adapter
can expose the same bounded operations later. MCP does not supply simulation physics or make
an execution reproducible; those depend on the model, solver, initial state and recorded inputs.

This is evidence of a feasible integration surface, not a completed dynamic-export test.

## Primary literature and vendor sources

| Source | Evidence | Limit of the evidence |
|---|---|---|
| [AVEVA Process Simulation product page](https://www.aveva.com/en/products/process-simulation/) | Dynamic mode and built-in Python scripting are product capabilities | Does not establish local licence entitlement, API compatibility or export performance |
| [AVEVA World 2023: scripting automation with Thyssenkrupp](https://www.aveva.com/en/perspectives/presentations/2023/maximize-your-operational-excellence-with-aveva--process-simulation-and-scripting-automation--a-digital-twin-story-by-thyssenkrupp-uhde-gmbh-and-aveva/) | Vendor/customer account of automated prepared-case execution and data exchange | A case study, not our dynamic time-series acceptance proof |
| [Liang, Groll and Sin, 2026 preprint](https://arxiv.org/abs/2601.11650) | Demonstrates APS Python API integration through MCP for flowsheet analysis and construction | The reported APS 2025 cases do not prove unattended dynamic capture or exact replay on APS 2026 |
| [Authors' APS-Agent repository](https://github.com/gsi-lab/APS-Agent) | Published MCP tool definitions and setup requirements; core implementation distributed as compiled Python 3.13 modules | Not a drop-in choice for this project's Python environment; dynamic stepping/capture still requires separate verification |
| [MCP architecture documentation](https://modelcontextprotocol.io/docs/learn/architecture) | MCP is a client/server protocol exposing operations and data to AI applications | An optional interface over our generator; no need to route each sample through an LLM |

Sources were consulted on the research date. No vendor-owned APS MCP server was verified in
this search; the identified APS-Agent project is academic/community work. No claim of exhaustive
coverage is made. Other AVEVA products (DYNSIM, PRO/II, PI, Edge) are not evidence of APS APIs.

## Local evidence

Paths below are relative to the current Windows user's profile unless stated otherwise.
Only application binaries, shipped documentation and SDK source/examples were inspected.
Licensing files, credentials and application logs were not read.

| Item | Observation | Meaning |
|---|---|---|
| Registry | APS and Excel add-in entries include build `10.0.1.1532`; an older `4.3.0.0` entry also exists | Registry alone is ambiguous; use executable metadata to identify the target |
| `AppData/Local/SimSci/SimCentral/Client/SimCentral.Client.DesktopUI.exe` | File version `10.0.1.1532`; product version starts `10.0.1` | Identifies the installed desktop binary; does not prove a usable licence |
| Installed Simulation Building Guide | Version 2026; Dynamics, Trend export and Script Runner chapters | The installed product documents transient simulation and reporting |
| `Downloads/AVEVA Process Simulation 2026 Patch 1/AVEVA Process Simulation 2026 Patch 1/Toolkits/ScriptingInterface.zip` | Matching Scripting Interface SDK found and read in place without extraction | SDK is available locally, not merely a hypothetical download |
| ZIP `packages/simcentralconnect/setup.py` | Package version `10.0.1`; declared Python minimum 3.8 | Must still validate Python.NET, bitness, .NET and our chosen interpreter together |
| ZIP `requirements.txt` and `readme.md` | Python.NET and local binding package; 64-bit Python example includes 3.11; APS must be running | Use Poetry-managed Python; do not follow the README's global pip instructions in this repository |
| Project environment module discovery | `simcentralconnect` not found | No Python binding connection has been tested here |
| Installed `Data/SimCentral Examples/Simulations` | Example `.simx` models present; guide documents Dynamics for C1 Water Methanol Separation | Candidate model exists; selection, licence and convergence require a supervised proof |

The installed examples also include C1 Detailed Engineering and G2 Deethanizer variants.
The guide describes multiple flow, level, temperature and pressure control loops for the
deethanizer. These make it a useful instrumentation candidate, not a verified tag inventory.
The user accepts any existing model whose process tags/sensors are credible, about ten
initially mapped signals, and Python before MCP. Select by measured coverage rather than
fixing C1 or inflating internal solver-variable counts.

The SDK also ships C# examples and a .NET interface. The first recommendation remains Python,
which matches the repository constitution. No proprietary package or model is copied into Git.

Additional read-only checks before G3 found Poetry's Python 3.11.9 in 64-bit mode and
the Windows .NET Framework Full registry release value `533509`. No running process
matching `SimCentral*` was observed at that inspection. These are prerequisites/observations,
not a successful .NET load or SDK session. The binding source documents local assembly
discovery, including the `Scripting/DotNetFwk` directory and an optional `SC_INSTALLDIR`
override; it was read, not imported or executed. The G2 deethanizer detailed-engineering
`.simx` file begins with XML, so a future read-only inventory can inspect its structure
without opening or mutating a simulator model. No model content/count claim follows yet.

The SDK README also describes server-component-only advanced use. That establishes a
documented research path, not verified headless operation, entitlement or approval to
introduce a persistent Windows platform service. Keep the initial supervised command model.

### Static candidate-model inventory

A subsequent read-only XML inspection of the installed detailed-engineering examples
provided the following counts. XML external resolution and DTD processing were disabled.
No model was imported, opened, solved or changed, and no proprietary model was copied to Git.

Implementation-context research also checked the [Python.NET runtime documentation](https://pythonnet.github.io/pythonnet/python.html)
on 2026-12-01: Windows supports the .NET Framework (`netfx`) runtime, and explicit runtime
selection must occur before importing `clr`. This is relevant to the SDK's `DotNetFwk`
assembly path. Keep runtime loading confined to an explicitly selected AVEVA adapter;
the presence of compatible-looking prerequisites is not a successful assembly load.
No dependency version is selected or installed by this research note.

| Installed example | Top-level model definitions | `PID` definitions | Valve definitions | Other coupled process definitions | Saved snapshots / scenarios |
|---|---|---|---|---|---|
| G2 Deethanizer Detailed Engineering | 33 | 6 | 9 | One column, drum, pump, `HX` and `HXTR`; three `Trans` definitions | 2 / 3 |
| C1 Water Methanol Separation Detailed Engineering | 31 | 6 | 9 | One column, drum, pump, `HX`, `HXTR` and header; two `Trans` definitions | 2 / 2 |

These are exported top-level model-definition counts, not counts of physical equipment,
transmitters or independently simulated signals. G2 explicitly contains controller names
`TC1`, `TC2`, `PC1`, `LC1`, `LC2` and `FC1`, plus `Trans` names `TI1`, `TI2` and `FT1`.
This supports investigating realistic control/measurement coverage rather than inventing
ten unrelated variables. It does not establish actual variable units, dynamic readiness,
sample availability or sensor completeness.

The XML's saved `Variables` lists contain sparse overrides such as controller limits,
tuning parameters and outputs; one controller has no saved variable entries. Consequently,
counting XML variable nodes as sensor tags would be wrong. Use the SDK's resolved variable
inventory and model/library definitions during the live proof. Both detailed-engineering
models remain credible candidates; select on actual dynamic/sampling proof rather than
static counts alone. Saved snapshot/scenario presence does not prove adequate restoration.

G4 context collection corrected the snapshot counts: a third XML child describes table
columns and is not a snapshot. Both saved models and both actual snapshots are in `Process`
mode, not Dynamics. The adapter must initialize Dynamics on its owned copy and establish
a dynamic baseline rather than assume one is shipped. The installed G2 guide and scenario
definitions use Process baseline `Pro 1`, solve, FluidFlow/solve, then Dynamics. They also
identify supported process-input examples: `FC1.SP` at 15,000 kg/h and `TC2.SP` at 120 C.
These are evidence-based pilot candidates, not a claim they have been run together here.
The matching SDK documents structural `Query` fields including name, type and `uom`;
use that resolved metadata rather than infer units from sparse XML overrides.

## Documented operations and remaining proof

The following names were read from the matching SDK's API HTML and Python samples. They are
vendor operations, not proposed signatures for our application ports.

| Operation | Documented capability | Proof needed before relying on it |
|---|---|---|
| `simcentralconnect.connect` | Connect to running APS and obtain manager services | Connection, timeout and licence failure handling in the selected Poetry environment |
| `ISimulationManager.GetSimulationStatus` | Inspect input, specification and solved state | Distinguish completed steps, busy work and failed convergence |
| `RunDynamics` | Request dynamic execution; boolean result documents command dispatch | Determine run-time argument semantics, completion detection and cancellation |
| `RunSingleStep` | Execute one configured dynamic step with a solved-status result | Establish actual elapsed time, adaptive-step behaviour and sampling alignment |
| `GetSimulationTimeDetails` | Return simulation time and configured time-step values | Preserve actual simulated time; do not substitute wall-clock polling time |
| `IVariableManager.GetVariableValue` | Read one or multiple values with units | Ensure a batch belongs to one solved simulation instant, not changing states |
| `IVariableManager.SetVariableValue` | Set a simulation variable | Restrict to approved inputs on a disposable fictional model copy |
| `ISnapshotManager.RevertSnapshot` | Revert a named snapshot | Determine what dynamic state/history it restores; do not assume full solver checkpoint semantics |
| `TriggerStopSolve` | Dispatch a stop trigger | Confirm stopping, retain partial-run diagnostics and avoid duplicate runs after timeout |

The installed guide describes adaptive internal time-step reduction and possible rollback to
the last solved state on failure. Repeated polling can therefore duplicate a time or observe
stalled simulation time. A request acknowledgement or readable last value is not a valid sample
completion signal. Freeze extraction semantics only after the local proof.

## Proposed responsibilities

| Responsibility | Owner |
|---|---|
| Physical dynamics, coupled process responses and convergence | AVEVA model and solver |
| Bounded execution, time/status checks, variable/unit mapping and capture | Python host automation adapter |
| Exact repeated delivery from a completed capture | Platform replay operation |
| Sensor noise/defects, masking/reset composition and private fault labels | Future fault dossier; do not distort the physics model to fabricate instrument faults |
| Declarative experiment timelines, priority-ranked evidence and optional MCP entry point | Future YAML scenario dossier |

Only explicitly mapped model variables represent AVEVA-generated points. Do not replicate a
small flowsheet across 2,050 tag IDs and claim independent physical simulation. Existing
fictional inventory, scan policies and consumer catalogue bytes remain unchanged; an approved
mapping binds a small subset or declares an explicit separate simulation namespace.

## Initial proof and acceptance direction

1. Identify a fictional model copy and initial snapshot; document its dependency/library versions.
2. Connect, enumerate a small allowlisted variable set and verify units/types without changes.
3. Advance dynamics, confirm actual time and solved state, and capture coherent sample batches.
4. Apply approved concurrent process inputs at declared simulated instants; capture responses
   and private intervention labels, with requested and confirmed application times separated.
5. Start with about ten signals from a reviewed sensor inventory over a proposed simulated
   hour at a one-second output grid. Record
   achieved simulated-seconds per wall-second and actual coverage; these are starting targets,
   not measured capability. Reject unsupported grids rather than silently interpolate.
6. Repeat from the initial condition twice; compare using engineering tolerances fixed at G4.
   Separately prove exact replay/chunk equality from one accepted immutable capture.
   A six-hour replay request against a one-hour capture ends at its declared boundary;
   it cannot establish six hours of physical history by repeating the hour.
7. Test disconnection, stalled/nonconverged solver, unknown variables/units, timeout and partial
   capture. Never manufacture missing values or label a partial capture complete.

Native solver-state serialization, arbitrary numerical range clipping, the old reference-loop
correlation band and per-point seeded independence are not inherited promises. Simulator
topology can couple all variables. Replay should be invariant to read selection and chunk size;
fresh solver runs are assessed by a different, explicit repeatability protocol.

## Deployment and policy constraints

APS is a licensed Windows application outside the Linux Docker Compose stack. Treat it as an
external experiment-authoring tool, with a host-side producer as a proposal to review at G3/G4;
do not claim it runs in our containers. Platform consumers replay completed captures read-only
through the existing Compose environment. If a persistent host platform service is required,
review the runtime policy before implementation rather than silently introducing an exception.

RT01 read-only acquisition remains intact: scenario-authoring writes target only an isolated
fictional simulation, never a plant, PLC, DCS or historian. No connection to PI or live data is
needed. A future MCP wrapper should expose allowlisted experiment operations, not arbitrary
Python evaluation, shell execution or unrestricted variable/model mutation.

Use the installed/licensed SDK only after verifying entitlement and redistribution rights.
Normal CI uses replay fixtures whose redistribution is permitted; a fake adapter proves only
adapter contracts. Mark the licensed Windows integration separately and require an actual
successful local run before claiming the backend works. Do not execute the shipped sample
scripts unchanged: some import models, change values and close all open simulations.
