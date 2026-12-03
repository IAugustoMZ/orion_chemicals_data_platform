# ADR-0041: We stream synthetic values from native state

- **Status:** Accepted
- **Date:** 2026-12-02
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT17, RT28

## Context

Card 03 implements the reference-v1 profile already frozen at G4 and the counter draws of
ADR-0039. `SourceResult` is immutable and must contain its final continuation when returned,
while its sample iterable must fit the approved buffer bound even for a full day. The
request's logical experiment differs from its execution slice. Selecting fewer points cannot
remove hidden driver or alarm dependencies, and selecting a different order cannot reseed them.

## Decision

Compute final native state in a bounded numerical pass, then expose a repeatable lazy sample
iterable from the same incoming state and addressed innovations. Retain 21 shared-driver
values and all eight continuous responses/noises, project discrete values with native types,
and emit each private event label only in the slice containing its logical onset.

This implements the approved contracts without changing their acceptance targets or limits.

## Alternatives considered

| Option | Memory | Final continuation at return | Outcome |
|---|---|---|---|
| Numerical prepass and repeatable projection | One instant plus bounded history | Available and immutable | Selected; repeats numerical work |
| Materialize a full result | Grows with requested history | Available | Rejected by the buffer contract |
| Mutate continuation during consumption | Bounded | Depends on consumption | Rejected by immutable result semantics |
| Persist intermediate samples | Bounded RAM, adds disk I/O | Available | Capture storage belongs to card 04 |

## Consequences

- Time zero is the declared centre with zero noise. A sample at second `i` reflects the
  constant input over the preceding interval; delay `d` addresses input `i-1-d`.
  The setpoint itself changes immediately, while response channels follow their frozen taus.
- Draw keys are canonical JSON arrays of schema, profile, seed, stable channel/driver,
  purpose and absolute index. Two disjoint 52-bit hash portions produce open-interval uniforms
  for Box-Muller. Runtime version is reported; bitwise cross-platform math is not promised.
- State binds to the complete profile, seed, UTC origin, logical end and grid, excluding
  chunk length and read selection. Its schema and next-position/index agreement are checked
  before draws. All ten evaluated channels count against the work cap, including hidden ones.
- Private label identity includes event, affected channels, actual clipped logical interval
  and parameters; it excludes seed and execution slicing. Concatenating successive slices
  yields one label per event. Values carry no label payload.
- The prepass doubles numerical computation when samples are consumed. Revisit only after
  measurement demonstrates a need, preserving immutable continuation and bounded memory.
  This fixture is an approximation, not a calibrated physical model or a throughput claim.

## Diagram

```mermaid
sequenceDiagram
    participant Caller as "Caller"
    participant Generate as "GenerateSynthetic"
    participant Stream as "Bounded trajectory"
    Caller->>Generate: Validated request and optional native state
    Generate->>Stream: Advance numerical history to final index
    Stream-->>Generate: Immutable final state
    Generate-->>Caller: Result with final continuation and lazy samples
    Caller->>Stream: Iterate samples from incoming state
    Stream-->>Caller: Canonical clean samples, one instant at a time
```

The numerical pass retains no sample list. Iteration reconstructs identical states and
projects requested channels, keeping label publication separate from value consumption.
