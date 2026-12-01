# ADR-0035: We support portable generation and explicit backend selection

- **Status:** Accepted
- **Date:** 2026-12-01
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT17, RT28

## Context

After approving the AVEVA-backed PRD, the user pointed out that only this machine has AVEVA
and requested a fallback. Replay already removes the simulator from consumption, but cannot
create a new trajectory without an existing permitted capture. Development and CI must not
require this workstation, a proprietary runtime or a remote licence/session.

The first fallback should be small enough to review alongside the source integration.
The former full equipment-profile renderer would add much more scope. AVEVA still provides
the preferred physical experiment source; a synthetic model has a different fidelity claim.

The user selected seeded synthetic generation as the portable default, one coherent process
with about ten signals, and clear failure with explicit backend reselection after AVEVA errors.

## Decision

Offer explicitly selected `synthetic`, `aveva` and `replay` backends behind a common
clean-sample contract, with a bounded seeded synthetic reference process as the portable
default. Preserve backend provenance and never substitute a failed run's backend silently.

## Alternatives considered

| Option | Works without AVEVA | Generates new trajectories | Outcome |
|---|---|---|---|
| AVEVA plus replay only | With an existing permitted capture | No | Insufficient fresh generation on other machines |
| Bounded synthetic backend plus optional AVEVA and replay | Yes | Yes, with explicitly different fidelity | Selected by the user |
| Restore the entire former handcrafted renderer | Yes | Yes | Too broad for the initial fallback |
| Use this machine as a shared remote simulator | Depends on its availability/licensing | Potentially | Adds remote service, entitlement and availability concerns |
| Adopt another physics simulator now | Requires new research/setup | Potentially | Separate future decision, not necessary for the bounded fallback |
| Silently fail over after AVEVA failure | Yes | Yes | Conceals a changed experimental method and failure |

## Consequences

- Supersede ADR-0034's AVEVA/replay-only source policy. Keep its local SDK/capture evidence
  and risks through the [research record](../../../specs/005-signals-signal-faults/aveva-research.md).
- Normal environments and Compose use the portable implementation. Vendor dependencies are
  optional and loaded only for an explicitly selected AVEVA path; import and test collection
  on other machines must work without the SDK or its files.
- The initial synthetic profile describes about ten meaningful reference-process channels
  with shared disturbances, gains/delays, response, independent variation and concurrent
  process inputs. It does not rebuild a full industrial plant or claim calibrated physics.
- The common contract preserves point/time/value/unit/type/policy and separate private labels.
  Validate capabilities before work; backend-specific solver/state requirements remain explicit.
- Record requested/effective backend, profile/model identity, seed when applicable and versions.
  Replay also records the capture hash and original generation backend. No mode switch or
  mixing of physical and synthetic rows is allowed within a run.
- Seeded synthetic generation must preserve values/labels/state across chunks, native-state
  restoration and unrelated point additions in the supported environment. Fresh AVEVA runs
  use predeclared tolerances; replay of an accepted capture is exact. These claims differ.
- An unavailable or failed requested AVEVA run remains a visible failure. Suggest an explicit
  new synthetic/replay run rather than reporting substitute output as AVEVA success.
- CI must prove fresh synthetic generation and portable replay without vendor dependencies;
  separately report licensed integration results. Passing fallback tests cannot satisfy an
  AVEVA acceptance criterion.
- The existing card verifier rejects skipped AC-marked tests, including in CI. The
  [backlog](../../../specs/005-signals-signal-faults/backlog.md) therefore pairs real licensed
  proof with portable AC regressions through the current adapter using permitted recordings
  of that proof. Keep opt-in live tests separate from AC markers and require reviewed live
  evidence bound to adapter/model/settings versions before physical completion. CI establishes
  regression against the recorded boundary, not a new live solver run. Neither invented
  recordings nor fake-only tests replace the local proof; do not change the harness to skip it.
- Keep sensor faults and the YAML/MCP workflow in the agreed dependent dossiers. Their later
  scenarios select a backend and must reject unsupported capabilities rather than silently
  weaken an experiment.
- Reopen G1 because the portable generator adds deliverables. Freeze numerical profile and
  acceptance parameters at G4. Revisit scope partitioning if the complete specification
  cannot fit the retained 50-line cap; do not hide scope in annexes.
- During G2 review the user made successful AVEVA feasibility the primary goal, requested
  persistent documented troubleshooting, and retained portable progress if a real external
  blocker remains. Portable success does not satisfy or close physical acceptance.
- Keep validation smoke-oriented: a few representative process and failure scenarios, with
  several AC markers where appropriate. Preserve required acceptance metrics and edge-case
  branches without a combinatorial test matrix. The shared smoke groups and recorded/live
  proof policy are in the backlog; no quality-gate or failure-limit bypass is authorised.

## Diagram

Card 01 implements this decision with immutable native contracts in `domain/process_source`,
small application Protocol ports and `SelectProcessSource`. Validation precedes lazy factory
construction, and adapter failures propagate without another backend being attempted. The
existing inward import rules cover these modules. Concrete factories and CLI wiring arrive
with their respective cards; their absence does not imply a working generator.

```mermaid
flowchart LR
    S["Explicit source selection"] --> P["Portable seeded generation"]
    S --> A["External physical capture"]
    S --> R["Accepted-capture replay"]
    P --> C["Clean samples and backend provenance"]
    A --> C
    R --> C
    C --> F["Later fault composition"]
```

Nodes denote application responsibilities rather than deployed tools. Source selection happens
before execution. Each path produces the common projection without asserting identical physics;
the fault layer consumes those clean values later.
