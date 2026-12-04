# ADR-0043: We confirm physical capture before publication

- **Status:** Accepted
- **Date:** 2026-12-04
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT17, RT28

## Context

Cards 02 and 04 establish a verified dynamic baseline and a canonical capture store.
Neither alone demonstrates a complete physical trajectory. SDK dispatch acknowledgements
can precede idle state, and a setpoint specified in kg/h or C is different from its stored
kg/s or K representation. The approved card 05 requires two one-hour physical runs with
fixed interventions, exact grid keys and independently fixed numerical tolerances.

## Decision

We use a capture-specific native session port and require coherent solved frames and
confirmed engineering-unit interventions before returning a completed source result.
We publish through the existing capture store and record measured baseline repeatability
separately from canonical content identity.

## Alternatives considered

| Option | Completion evidence | Coupling | Outcome |
|---|---|---|---|
| Capture-specific port over existing owned access/read helpers | Confirmed time, status, readback and isolation | Native application types | Selected |
| Extend capability preparation/export into a universal session port | Same checks possible | Capture depends on unrelated lifecycle operations | Rejected; ports should describe the caller's needs |
| Publish rows directly after dispatch | Acknowledgements only | Exposes incomplete data | Rejected; cannot establish physical acceptance |
| Interpolate or relabel synthetic substitutes | Fabricated grid or values | Conceals source failure | Rejected by G4 |
| Compare capture hashes for fresh solver reruns | Requires bitwise equality | Confuses numerical reproducibility with replay | Rejected; G4 fixes an analog tolerance |

## Consequences

`CaptureAveva` validates the complete one-hour request before opening a session, collects
3,600 instants within the approved batch bound, and keeps labels separate from samples.
The adapter imports a fresh owned model, verifies metadata and baseline restoration, and
only assigns the two approved setpoints. It preserves finite excursions without clipping.
Success checks isolation and closes the idle owned copy; failures retain owned artifacts
and diagnostics, with bounded stop/inspection and no blind mutation retries.
The coherent reader owns its activity/status checks; a separate duplicate precheck is omitted.
A remaining-budget decorator bounds every read request, and private progress records expose
actual solver time every five simulated minutes without another SDK query.

Closing a completed capability probe after its export prevents that idle owned model from
blocking isolated snapshot-preference restoration during capture. Unrelated sessions remain
untouched; snapshot restoration still refuses to change global preferences while they are open.

Two successful captures can differ within the frozen analog tolerance. Exact replay reads
either accepted capture without rerunning the solver. Live evidence is bound to code,
model, mapping and runtime identities; permitted native recordings support portable
regression checks but do not turn skipped licensed checks into physical success.
Revisit the bounded buffering approach if a future approved pilot exceeds 3,600 instants;
larger physical runs require streaming with equally strict publication checks.

## Diagram

```mermaid
flowchart LR
    U["CaptureAveva"] --> P["AvevaCaptureSession port"]
    P --> S["CaptureSession<br/>owned model and coherent reads"]
    S --> A["<img src='https://www.aveva.com/content/dam/aveva/images/logos/aveva/header-logo.svg' width='64' height='28'/><br/>AVEVA<br/>licensed desktop"]
    U --> R["Complete native result"]
    R --> W["WriteCapture<br/>existing verified manifest"]
    R --> C["Frozen two-run comparison"]
```

The use case sees native frames through its small port. The owned adapter alone controls
the external simulator. Publication and numerical comparison consume complete native results.
