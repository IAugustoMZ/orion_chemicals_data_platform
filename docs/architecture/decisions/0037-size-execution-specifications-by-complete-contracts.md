# ADR-0037: We size execution specifications by complete contracts

- **Status:** Accepted
- **Date:** 2026-12-01
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT17, RT28

## Context

The dossier's PRD imposed a 50-line execution-specification limit. The required G4 template
already contains 49 lines of headings and table structure before required diagrams and
the actual source contracts, behaviour, threat mitigations and validation coverage.
The earlier functional split usefully separated faults and scenario development but could
not resolve a conflict between template completeness and the document line count.

The user accepted the exact amendment in the
[size review](../../../specs/005-signals-signal-faults/specification-size-review.md).
This is a local dossier constraint change, not a harness or constitution amendment.

## Decision

Replace 005's arbitrary line cap with a concise, complete execution specification organized
by backlog card. Split work by distinct deliverables or dependencies, retaining all required
contract, design, threat-model and focused validation sections.

## Alternatives considered

| Option | Completeness | Review cost | Outcome |
|---|---|---|---|
| Concise complete specification | Preserves required template and implementation decisions | Review by card and compact tables | Selected by the user |
| Repeatedly split to meet 50 lines | Template conflict remains even for a small dossier | More gates without resolving the structural issue | Rejected |
| Move essential contracts into annexes | Meets a cosmetic count only | Reviewers must reconstruct the contract across files | Rejected |
| Omit required sections or change the harness | Weakens governed review or broadens scope | Unrelated governance changes | Rejected |

## Consequences

- Renew PRD approval at G1, then reconcile the backlog's inherited reference at G2.
  Do not edit human approval records or draft later artifacts before the relevant gate passes.
- Preserve the approved AVEVA-primary goal, portable default, explicit backends, interface
  choices and focused smoke-test policy. No product capability is added or removed.
- Organize behaviours and implementation steps by the six backlog cards; avoid duplicating
  their prose or building a combinatorial test matrix. Keep diagrams and mitigations explicit.
- The agreed clean-source/fault/scenario dossier split remains. ADR-0033/0035 references to
  the former size constraint are historical context; this decision supersedes that constraint.
- Revisit if the execution contract becomes too broad to review card by card. Prefer a
  coherent deliverable boundary rather than a document-length workaround.
