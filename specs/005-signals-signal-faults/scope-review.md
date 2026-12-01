# Scope review before G4

> Historical split record. On 2026-12-01 the user requested an AVEVA-backed source.
> The [revised PRD](prd.md) and [feasibility research](aveva-research.md) now propose
> providing portable synthetic generation, optional physical capture and exact replay.
> The current six-card [backlog](backlog.md) replaces the earlier renderer cards; see
> [their archive](migration-pre-backend-backlog.md). The clean-source/fault/scenario split
> remains; the former implementation and numerical
> promises below are migration context, not execution authority.

Date: 2026-12-01. The user agreed this split in chat. The revised 005 PRD has fresh
G1 approvals. The current portable/optional-AVEVA backlog and local-source approach have
passed G2/G3; G4 has also passed. No implementation card has started. Later dossiers
have not been created. The former
combined YAML approach is preserved in [migration-scenario-approach.md](migration-scenario-approach.md).

## Constraint found

The former PRD required: "Keep the execution specification within
50 lines; split the dossier if its scope cannot be specified clearly within that limit."
That local constraint was replaced by ADR-0037 and renewed approvals.
The [specify skill](../../.agents/skills/sdd-specify/SKILL.md) also requires behaviour,
contracts, architecture, design, STRIDE, validation and documentation coverage, retaining
the template sections. An execution-ready specification of the current combined scope
cannot meet both requirements clearly. Moving essential semantics into unbounded annexes
would defeat the purpose of the limit.

## Recommended split

The following identifiers are proposals, not created dossiers or approved scope changes.
All existing acceptance criteria remain assigned; no feature is silently dropped.

| Dossier | Scope | Existing backlog allocation | Dependency |
|---|---|---|---|
| 005 Signals and process behaviours | Stable grid, independent random streams, continuation state, equipment profiles, related signals, process events and in-memory process labels | Cards 01-03 | Merged plant and time core |
| Proposed 006 Sensor faults and schedules | Nine fault kinds, deterministic overlap/reset semantics, rate-driven schedules, mandatory coverage and in-memory fault labels | Cards 04-06 | 005 |
| Proposed 007 YAML scenarios and validation evidence | Scenario definitions, immutable resolved plans, CLI, importance-ranked findings, private evidence and end-to-end validation | Card 07 plus approved G3 interface decisions | 005 and 006 |

RT17 policy preservation stays in 005 and is reconciled in 007. RT28 fixture inputs are
recorded by each relevant operation and assembled by 007. None completes platform
completeness or capacity verification. Fictional inputs and no credentials remain constraints.

## Interface boundaries to preserve

| Producer | Contract required by the next dossier |
|---|---|
| 005 | Ordered clean samples, immutable point/profile inputs, explicit continuation state and separately accessible process labels |
| 006 | Observed samples composed over clean references, deterministic fault definitions/schedules and separately accessible fault labels |
| 007 | YAML validation/resolution into those existing typed inputs; reproducible evidence and explicit mandatory checks |

Develop scenario-as-code as an Orion experiment model in 007, with YAML as its authoring
format. Preserve concurrent process events and sensor faults, the fixed seed protocol,
source/effective fingerprints and importance scores 100/90/70/40 from the approved approach.
The first two dossiers must expose parameters rather than embed assumptions that only a
hard-coded validation fixture can use. Their numerical tests precede the YAML adapter.

## Approval and delivery consequences

1. Agree the scope split here before changing approved artifacts or creating dossiers.
2. Revise 005's PRD, backlog and approach to the retained scope. Those edits invalidate
   their existing approvals; review and approve the affected gates in order.
3. Create each later dossier through `sdd new` only after agreement, on its own branch,
   mapping its requirements and reviewing G1 through G4 independently.
4. Retain the combined acceptance-criterion mapping during migration. Card 07's
   integration checks move to 007; the domain-level proofs stay with their producers.
5. Build only individually approved cards after their dossier's G4, with a separate PR
   and human merge for each card. Verify the 50-line limit again for each smaller spec.

## Alternative requiring an explicit PRD change

Keep the combined dossier and replace its 50-line cap with a completeness/readability
criterion. This avoids cross-dossier sequencing but requires reopening G1 and checking
downstream approval validity. It is not authorised by the current PRD. A compressed
50-line index pointing to the real specification elsewhere is not recommended.

## Current state

`sdd status 005` confirms G0-G4 passed. No approval record has been edited by the agent.
Execution documents are complete; individual cards still await approvals and implementation.
Original deferred cards are preserved in [migration-deferred-cards.md](migration-deferred-cards.md).
The former approach and proposed ADR-0032 remain available as migration sources,
not as execution authority for the narrowed scope. The harness determines gate validity
from artifact digests; previously approved unchanged downstream text can appear valid
again after an upstream reapproval, so review the actual scope before progressing.
