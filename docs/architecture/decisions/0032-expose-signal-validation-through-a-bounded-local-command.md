# ADR-0032: We expose signal validation through a bounded local command

- **Status:** Proposed
- **Date:** 2026-12-01
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT17, RT28; preserves RT01 and RT36

## Context

The approved signal/fault backlog supplies callable rendering and scheduling operations plus
private evidence. Card 07 explicitly leaves invocation to G3. Acquisition implementers need
continuation state without file I/O; reliability engineers need to run the fixed scenarios
and inspect explanations without writing integration code. At G3 review, the mentor requested
scenario-as-code authored in YAML and exploration of the concept, with importance-ranked
inspection and fresh-directory reruns after interruption. The existing generator exposes
local commands with seed/output options and keeps plant answers beneath `truth/`.

The scope excludes event-file publication, acquisition orchestration and calibration to an
operating plant. The one-day selected-point render and 30-day schedule-only coverage check
must remain distinct. Exact numerical contracts and parameter tables are still for G4.

## Decision

Expose trusted in-memory rendering/scheduling operations and a thin `tssource signals validate`
command that resolves versioned YAML scenario definitions into immutable execution plans and
produces importance-ranked private evidence. Develop this as a small Orion-specific
scenario-as-code concept, with explicit continuation and fresh-directory validation reruns.

## Alternatives considered

| Option | Human workflow | Integration boundary | Decision |
|---|---|---|---|
| Callable operations and test suite only | Engineers must write code or locate temporary test output | Small and reusable | Insufficient for repeatable human inspection of evidence |
| Callable operations and hard-coded named fixtures | Easy to invoke but timeline changes require implementation edits | Small but weak experiment review boundary | Rejected after G3 feedback |
| Callable operations and YAML-driven bounded command | Scenario diffs expose experiment changes; findings have explicit priority | Existing PyYAML adapter, no new service | Selected for G3 review |
| General generator/run command now | Supports arbitrary profiles and full event history | Pulls acquisition and publication into this slice | Outside approved scope |
| Web service or dashboard | Adds hosting, transport and screens | Expands contracts and dependencies | No identified need in this dossier |

## Consequences

- Human validation and later acquisition can share numerical use cases without importing a
  CLI or file adapter into the domain/application layers. No new library is needed.
- Scenario-as-code is a working project concept, not an adopted general framework. Its first
  version supports the approved process/fault vocabulary and bounded work through YAML;
  existing PyYAML handles syntax outside the domain/application layers.
- Scenario definitions, resolved plans, seeded realisations and evidence are distinct. Record
  source/effective configuration fingerprints and seed overrides; do not silently take the
  scenario seed from environment settings.
- Inspect score-100 untrustworthy evidence, score-90 failed mandatory checks, score-70 fault
  timelines, then score-40 complete reproduction context. These ordinal scores prioritise
  investigation; all mandatory failures still fail validation and injected faults are expected
  information. The complete findings and priority reasons remain private and reproducible.
- Mixed-operation explicitly selects compatible overlap; isolated acceptance checks retain
  the PRD's proposed no-overlap default. Both policies are recorded in reproducible evidence.
- Deterministic evidence excludes execution path, chunk partition, wall duration and current
  timestamp. Separate validation execution records can retain those diagnostics.
- Local private files do not constitute a permission service. One writer owns each output
  directory; wait for successful completion and rerun into a fresh directory after interruption.
- G4 must specify the YAML schema/semantics, command mapping, priority mapping, error tests and
  limits within card 07, preserving all mandatory checks. General-purpose composition,
  constraint solving, executable extensions or behaviour beyond the approved backlog require
  explicit scope review; the proposed first version is an experiment in the concept.
- The [G3 approach and literature notes](../../../specs/005-signals-signal-faults/ux-approach.md)
  distinguish inspirations from Scenic, ASAM OpenSCENARIO and Chaos Toolkit from our own
  design choices. None is adopted as a dependency or claimed as a compatible standard.

## Diagram

```mermaid
flowchart LR
    H["Reliability engineer"] --> S["Versioned scenario definition"]
    S --> C["Local validation command"]
    C --> P["Validated execution plan"]
    A["Trusted acquisition caller"] --> U["Rendering and scheduling operations"]
    P --> U
    U --> R["Samples and continuation state"]
    U --> L["Separate private labels"]
    C --> W["Private evidence writer"]
    L --> W
    W --> T["Private evidence by importance"]
```

The local command coordinates bounded evidence generation; the trusted acquisition caller
receives in-memory values/state independently. Labels have a separate projection and stay
private. These nodes represent application roles, not external tools.
