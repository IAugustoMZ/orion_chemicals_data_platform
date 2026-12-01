# ADR-0034: We generate process trajectories with AVEVA and replay accepted captures

- **Status:** Superseded by ADR-0035
- **Date:** 2026-12-01
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT17, RT28; preserves RT01 and RT36

## Context

This initial AVEVA/replay-only proposal is retained as history. The user subsequently
requested a fallback because only one machine has AVEVA. ADR-0035 replaces backend
selection and portability policy while retaining the capture findings below.

The user requested using the installed AVEVA Process Simulation through scripts or MCP.
Inspection found build 10.0.1.1532, dynamic examples and a matching SDK ZIP with Python
bindings, stepping, time/status queries, variable reads and snapshots. No live connection
or capture was run. The [research record](../../../specs/005-signals-signal-faults/aveva-research.md)
separates vendor documentation, published APS/MCP work, local evidence and unproven capabilities.

The user selected any existing model with credible sensor coverage, about ten initially
mapped signals on one flowsheet, and Python first with MCP after the generator works.
Bespoke-renderer numerical promises cannot be transferred unchanged to a physical solver.
APS is a licensed Windows application external to the Compose platform.

## Decision

Propose bounded Python automation of AVEVA-generated trajectories, preserving accepted
captures for exact simulator-independent replay. Prove dynamic capture before MCP and
keep sensor defects separate from physical process evolution.

## Alternatives considered

| Option | Physical coherence | Repeatability and deployment | Decision |
|---|---|---|---|
| Continue the handcrafted renderer | Invented profiles and coupling | Portable deterministic tests | No longer the requested primary source; fallback requires explicit review |
| AVEVA Python capture and replay | Existing process model/solver | Windows authoring and portable accepted capture | Selected direction, subject to proof and G1-G4 review |
| Live APS reads for every platform/CI run | Same model | Requires licence/session and exposes numerical variability | Insufficient independent repeatability |
| Adopt APS-Agent immediately | Published APS/MCP precedent | Compiled Python 3.13 core; no local dynamic capture proof | Research reference, not an adopted dependency |
| Build MCP before automation | Adds agent access | Does not settle timing, capture or reproducibility | Deferred by the user |
| GUI clicking or assumed COM/OPC integration | Unverified surface | Fragile or product-dependent | Prefer the documented local SDK |

## Consequences

- Reopen G1 for the source and requirement changes. Revise backlog/approach in phase order
  after approval; neither authorises the former numerical build.
- RT02 adds a source contract; RT17 policies stay distinct from the output grid; RT28 records
  measured inputs without extrapolating plant-wide capacity.
- Fresh runs use predeclared numerical tolerances. Exact equality applies to replay of one
  accepted capture, not arbitrary solver versions, seeds or snapshots.
- Model choice requires an inventory separating states, ideal measurements, control points
  and actuators. Ten pilot signals do not represent 2,050 physical instruments.
- Interventions have intended/confirmed simulated times and private labels. Confirm actual
  time, solved state and coherent batches; dispatch acknowledgement is insufficient.
- Host scripting is external experiment authoring; consumers stay in Compose and read captures.
  G3/G4 must review this boundary. A persistent host platform service cannot silently bypass
  the runtime constitution.
- Mutate only an owned fictional model copy. Preserve originals and unrelated sessions;
  no live industrial connections or access to licensing secrets.
- SDK/model distribution rights and compatibility remain open. Do not vendor proprietary
  assets or claim backend proof from mocks or skipped tests.
- Proposed 006 retains faults/schedules; proposed 007 retains YAML, ranked evidence and
  possible MCP. This refines ADR-0033's split. ADR-0032 stays a future workflow proposal.
- Revisit if the proof cannot advance Dynamics, sample coherently, restore an adequate
  baseline or produce an authorised reusable capture. Report a blocker instead of
  quietly generating substitute synthetic data.

## Diagram

```mermaid
flowchart LR
    E["External experiment authoring"] --> C["Confirmed trajectory capture"]
    C --> R["Read-only replay boundary"]
    R --> F["Later sensor-fault composition"]
    E --> L["Separate intervention labels"]
    L --> V["Later private validation evidence"]
    F --> V
```

Nodes are responsibilities and data boundaries, not tool deployments. Authoring confirms
the trajectory before replay; labels follow a separate private path. G3/G4 must specify
concrete adapters and their deployment topology.
