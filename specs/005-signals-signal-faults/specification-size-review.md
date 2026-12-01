# Execution-specification size constraint

The amended constraint and execution documents have passed their human gates through G4.
No implementation card has started.

The user accepted the exact replacement below and both reviewers renewed G1 approval.
The backlog's final paragraph reflects that same constraint and both reviewers renewed G2
approval. Its six cards, acceptance criteria and dependencies remain unchanged. The
approved G3 interface choices also remain unchanged.

## Conflict

The former [PRD](prd.md) constraint required an execution specification within 50 lines
and another split if the complete contract did not fit. The
[Specify skill](../../.agents/skills/sdd-specify/SKILL.md) requires all template sections,
source/behaviour/component/contract/design/STRIDE/validation/decision/documentation tables,
before/after flowcharts, an entity relationship diagram and a class diagram.

The current [template](../../harness/templates/spec.md) already contains 49 lines of section
headings and table rows with just one placeholder entry per table. Required diagram blocks,
their explanations and this dossier's six behaviours, contracts and threats add further
lines. Removing blank space or dividing the backlog into more dossiers cannot resolve
the underlying template/line-cap conflict clearly. Large annexes would only hide the scope.

The previous scope split separated faults and scenario development usefully, but did not
resolve this structural conflict. Preserve that functional split; do not create more
dossiers merely to satisfy a count that the required template itself cannot meet.

## Proposed exact replacement

Replace the PRD's final constraint with:

> Build one approved card per branch after G4. Keep the execution specification concise and
> complete, organized by backlog card; include only the contracts, decisions and focused
> validation needed to implement safely. Split on a distinct deliverable or dependency,
> rather than an arbitrary document line count.

The revised PRD must receive the repository's required terminal approvals; the agent
cannot approve. The backlog's inherited line-cap reference must then be reconciled in
phase order. Existing G3 interface choices remain unchanged.

## Intended review size

Use one numbered behaviour group per backlog card, compact contract/profile tables and
six focused smoke groups. Keep implementation steps in plan.md and ordered work in tasks.md.
Retain the required diagrams, threat mitigations and measured-versus-projected distinction;
do not build a combinatorial test matrix or restate the entire backlog in prose.
