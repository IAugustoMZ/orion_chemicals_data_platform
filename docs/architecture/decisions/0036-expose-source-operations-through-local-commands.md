# ADR-0036: We expose source operations through local commands

- **Status:** Accepted
- **Date:** 2026-12-01
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT17, RT28

## Context

The approved PRD/backlog require a portable synthetic default, optional licensed physical
capture, exact replay and persistent effort toward AVEVA feasibility. Existing commands
use Typer handlers over operations wired by bootstrap. The former YAML/fault validation
approach belongs to a future dossier and does not fit the revised 005 scope.

The [G3 approach](../../../specs/005-signals-signal-faults/ux-approach.md) proposes the human
workflow. No production code or simulator execution is introduced by this decision.

The user selected the existing CLI, honest short replay with exit 0/end-of-history, and
one explicit step/restore probe against an owned copy during G3 chat review. The ADR remains
Proposed until the specification gate; terminal approval of the approach is still required.

## Decision

Expose callable source operations through a thin `tssource source` command group with
explicit physical probing, capture and replay. Keep licensed Windows experiment authoring
external to Compose and preserve source identity, private artifacts and actual coverage.

## Alternatives considered

| Option | Human workflow | Runtime consequences | Outcome |
|---|---|---|---|
| Extend the existing CLI | Familiar invocation and error conventions | Reuses the Python composition root | Selected in G3 chat review |
| Separate Python script | Direct automation but another entry point | Risks duplicated option/error/wiring rules | Callable operations remain available without another entry point |
| MCP first | Useful agent access | Adds transport before numerical capability is proven | User deferred it |
| Dashboard or web service | Visual/remote control | Hosting, auth and availability outside this slice | No current need |
| Persistent Windows simulator service | Shared execution | Changes runtime/deployment and licence assumptions | Separate policy review required |

## Consequences

- Proposed commands are `probe`, `capture` and `replay`; G4 freezes exact arguments,
  validation limits, schemas and structured statuses after G3 review.
- Default generation selects synthetic without vendor imports/probing. Physical calls are
  explicit. Replay retains original generation identity and capture hash, not a new physics claim.
- Physical `probe` can step/restore only an owned disposable copy; its name does not imply
  read-only behaviour. Preserve original assets and unrelated sessions.
- A short valid replay reports end-of-history and actual coverage. Selected exit 0 means
  honest completion of the available-data operation, not fulfilment of a longer history.
  Incomplete new capture and failed mandatory checks are always non-success.
- The explicit host command drives the external licensed application. Platform synthetic/replay
  stay in the supported Poetry/Compose environment; no hidden persistent service is introduced.
- Private completion manifests are published after data; replay verifies integrity/counts.
  Console output summarizes source/status/counts without dumping private labels or sample rows.
- Exact synthetic/replay equality and tolerance-based fresh physical runs remain distinct.
  Execution timing is separate from canonical reproducibility content.
- No interface mock proves solver feasibility. Use a walkthrough now and focused real/recorded
  smoke checks after G4. Investigate meaningful physical failures before reporting blockers;
  portable success never closes the physical goal.
- This refines ADR-0035. ADR-0032's YAML-driven ranked-evidence proposal remains input for
  the later scenario dossier; it is not an approved command scope for 005.
- Revisit if the CLI cannot express bounded ownership or the external-tool deployment boundary
  cannot satisfy runtime policy. Do not silently introduce a new host platform service.

## Diagram

```mermaid
sequenceDiagram
    actor Engineer as "Reliability engineer"
    participant Entry as "Local source command"
    participant Operation as "Selected source operation"
    participant Capture as "Private capture boundary"
    Engineer->>Entry: Explicit operation and inputs
    Entry->>Entry: Validate mapping, capabilities and ownership
    Entry->>Operation: Execute selected backend only
    Operation-->>Entry: Actual coverage, source identity and result
    opt Completed new capture
        Entry->>Capture: Commit verified completion manifest last
    end
    Entry-->>Engineer: Summary or explicit diagnostic
```

Participants represent responsibilities, not tool deployments. Validation precedes the
operation; completion publication occurs only for a verified new capture. The summary
exposes actual source/history rather than implying a backend switch or invented coverage.
