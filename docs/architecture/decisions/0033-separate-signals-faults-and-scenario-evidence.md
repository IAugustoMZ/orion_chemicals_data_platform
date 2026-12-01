# ADR-0033: We separate signals, faults and scenario evidence into dependent dossiers

- **Status:** Accepted
- **Date:** 2026-12-01
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT17, RT28

## Context

Dossier 005 combined numerical process behaviours, nine sensor faults and schedules,
and a YAML-driven validation workflow. Its approved PRD caps the execution specification
at 50 lines and requires a dossier split when that scope cannot be specified clearly.
The user agreed the concrete split in the
[scope review](../../../specs/005-signals-signal-faults/scope-review.md).
This records the direction; terminal approvals must bind to the revised artifacts.

## Decision

Keep clean signal rendering and process behaviours in 005, and move sensor faults/schedules
and YAML scenario validation/evidence to two dependent dossiers. Preserve typed numerical
boundaries and every existing acceptance criterion through the migration map.

## Alternatives considered

| Option | Reviewability | Delivery cost | Outcome |
|---|---|---|---|
| Three dependent dossiers | Focused numerical and experiment contracts | Additional gate reviews and integration sequencing | Selected by the user |
| Remove the 50-line PRD cap | One complete specification could be longer | Reopen the PRD with all combined complexity | Not selected |
| Compress the specification into an index with large annexes | Essential decisions remain dispersed | Preserves the line count only cosmetically | Rejected |
| Drop faults or YAML scenarios | Smaller immediate scope | Loses approved programme capabilities | Rejected |

## Consequences

- Reopen 005's G1 for the narrowed PRD, then revise/review G2 and G3 in order.
  Existing approval records remain intact; the harness determines their validity.
- Proposed 006 consumes clean samples and adds fault effects and labels; proposed 007
  resolves declarative scenarios into typed inputs and assembles validation evidence.
  IDs remain tentative until allocated by `sdd new` on their own branches.
- 005 must expose parameters and continuation state without importing YAML or file adapters
  into its numerical operations. Separate process labels preserve the private-answer boundary.
- The future scenario dossier retains concurrent causes, fixed-seed tests, mandatory checks,
  fingerprints and importance scores. The split is delivery sequencing, not removal of scope.
- ADR-0032 remains Proposed as the future scenario-workflow design source. It is not
  superseded or accepted by this split and does not authorise a validation CLI in 005.
- Each smaller specification must still satisfy the line limit. Revisit the partition if a
  smaller dossier cannot express its complete contract clearly; do not hide it in annexes.
- Combined end-to-end proof arrives after the numerical dossiers. Domain tests and typed
  boundary reviews are required earlier to expose integration assumptions.
