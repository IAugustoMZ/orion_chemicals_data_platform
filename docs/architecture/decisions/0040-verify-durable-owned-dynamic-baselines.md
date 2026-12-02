# ADR-0040: We verify durable owned dynamic baselines

- **Status:** Accepted
- **Date:** 2026-12-02
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT28

## Context

Card 02 implements the approved G2 capability proof under APS/SDK 10.0.1. Live experiments
found two preparation requirements. The Process-to-FluidFlow transition needs confirmation
of existing specified values. The SDK can acknowledge a snapshot rename and show it in client
metadata while the exported model retains the old name; reverting the new name then leaves
the solver at its stepped time. A successful boolean is therefore insufficient evidence.

Unrenamed native snapshots restored the selected values and clock twice. The frozen contract
requires a durable baseline named `orion-initial`, isolated copies and no invented values.
This decision records an implementation remedy within that approved preparation contract.

## Decision

We confirm only reviewed, explicitly flagged required values by writing their existing native
values back unchanged. We name the new snapshot in a private owned export, import it under a
fresh owned identity, and verify two real one-second step/restoration cycles before acceptance.

## Alternatives considered

| Option | Evidence | Result |
|---|---|---|
| Trust snapshot acknowledgements | Revert returned true while time and values remained at second 1 | Rejected |
| Rename through SDK, save, and use client metadata | Export and subsequent restoration still disagreed on the name | Rejected for the tested build |
| Keep the generated `Dyn 1` name | Restored correctly, but does not provide the declared durable name | Diagnostic only |
| Change only the snapshot name in the owned export and reload | Named baseline and both actual restorations passed | Selected |
| Modify the installed example or fabricate missing values | Would change original assets or physical evidence | Rejected |

## Consequences

- The preparation copy is preserved before closing only that owned session. A fresh execution
  copy avoids import collisions. Only one owned model executes dynamics at a time.
- XML handling rejects DTD/entity declarations, oversized input and ambiguous identities.
  The naming remedy changes one snapshot Name; byte-comparison tests preserve all other data.
- A fixed G2 allowlist limits confirmations to the 18 discovered required fields. Their
  native units and values are read first; no tuning or new engineering assumptions occur.
- State/history load preferences are read back and restored in `finally`. The operation
  refuses unrelated open sessions while temporarily changing those preferences.
- Actual time brackets a batched ten-channel read. Input/specification/solve flags and idle
  state must be confirmed. Step dispatch and solved acknowledgement do not replace that wait.
- Private prepared artifacts retain source/model/mapping/runtime/code fingerprints. Installed
  library source fingerprints and loaded library names have separate scopes; a source-package
  hash is not a guarantee about every repository definition.
- Verification covers the selected values and clock. It does not promise portable native
  solver checkpoints, a full-hour trajectory or exact replay; those have separate cards.
- Revisit this remedy when a newer matching SDK demonstrates persistent native rename and
  restoration against an exported model. Never infer that result from release numbering.

## Diagram

```mermaid
flowchart LR
    P["Owned preparation copy"] --> E["Private dynamic export"]
    E --> N["Change one snapshot Name"]
    N --> X["Fresh owned execution copy"]
    X --> V["Verify step and restoration twice"]
    V --> A["Accepted prepared artifacts"]
```

These are lifecycle artifacts and checks, not tools. The preparation export preserves the
failed-attempt context; acceptance follows observed solver state rather than acknowledgements.
