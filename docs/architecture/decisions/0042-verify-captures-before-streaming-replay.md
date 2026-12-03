# ADR-0042: We verify captures before streaming replay

- **Status:** Accepted
- **Date:** 2026-12-03
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT17, RT28

## Context

Card 04 implements the capture/replay contract approved at G4 and the format decision in
ADR-0039. Card 03 emits native values in profile order with separate logical-onset labels.
Preserving those values does not mean preserving incidental output order: capture files
must use UTC/point-ID order. A completed filename alone cannot establish valid content, and
a replay request cannot assume that all originally declared source points were captured.

## Decision

Stage bounded private canonical files, verify their byte identities and source grids, and
publish the completed manifest last. Before returning replayable data, validate the whole
archive; stream samples again only from the checked file version and expose recorded points.

This is an implementation of the existing approved contract, not a change to acceptance
targets, filenames, resource budgets or the separation from the physical pilot.

## Alternatives considered

| Option | Integrity before exposure | Memory | Outcome |
|---|---|---|---|
| Full validation then checked lazy samples | All referenced bytes, grids and labels checked first | One sample instant plus bounded metadata | Selected; repeats reading |
| Verify only after yielding the last row | Corrupt data may already reach consumers | Small | Rejected |
| Load every sample object into memory | Can validate first | Grows with the full capture | Rejected by the buffer contract |
| Regenerate from seed or rerun a solver | Does not preserve actual recorded observations | Requires a generator/runtime | Rejected |

## Consequences

- Schema 1 uses exactly the three canonical files under `truth/process-capture/`; optional
  `execution.json` holds write timing, throughput, local run path and attempt identity.
  Its changing bytes do not change the capture identity. Timing describes capture writing,
  including stream consumption, rather than industrial ingestion or a complete solver run.
- The canonical manifest records original source/request/provenance, actual history, counts,
  state identity and exact sizes/hashes of both data files. Its ID hashes canonical payload
  bytes excluding only its own ID. Metadata encoders normalize source/selection order while
  retaining native numeric types and original scan policies.
- Portable state is fingerprinted from the native continuation. Physical state uses the
  declared baseline hash; runtime session handles are not serialized as portable state.
  Capture checks reconcile seed/profile or model/baseline inputs with provenance.
- Per the approved JSON-metadata budget, manifests, execution diagnostics and process-label
  metadata are each capped at 2 MiB. Every JSONL row is capped at 16 KiB; the complete
  archive is capped at 512 MiB. Thus the native labels tuple is bounded metadata, while
  sample rows remain streamed one complete instant at a time.
- Reader/writer paths are fixed, check existing ancestors and reject symlink/reparse
  redirects and nonregular files. Writers require a fresh run and request POSIX 0700/0600;
  Windows uses the approved user-controlled ACL-inheritance boundary. Reads never create
  directories or modify capture/consumer bytes. This does not create an authorization service.
- File descriptor/version checks reject replacement and visible changes during or after
  verification. Hash/schema/grid validation remains mandatory; version checks do not replace
  content checks. Accepted captures are used as immutable local experiment inputs.
- Replay preserves original backend/hash and labels. Its recorded contract exposes only
  captured point IDs; labels retain their original affected-point scope. Native cursors bind
  capture, normalized point set, grid, logical origin/end and next origin-relative microsecond
  position. Empty/short intersections report actual coverage and end-of-history.
- Replay uses the approved local query limits, independent of the original source's tighter
  generation/extraction limits. Those original limits remain in the archived source contract.
  Thus a one-hour extraction limit cannot forbid a bounded six-hour local query over that
  captured hour; no request is dispatched back to the original source.
- Lazy sample I/O failures remain handled source errors. Producer errors with explicit
  operation/category/state context propagate unchanged and are retained in private failure
  diagnostics. A source mutation with unknown outcome must not become a generic storage
  retry instruction merely because its samples were being staged.
- Revisit repeated full-file validation only after measurement motivates another strategy
  that preserves verification before exposure, exact stored values and bounded memory.

## Diagram

```mermaid
sequenceDiagram
    participant Source as "Native source result"
    participant Writer as "Private capture writer"
    participant Files as "Private fixed files"
    participant Replay as "ReplayCapture"
    Source->>Writer: Stream values and separate labels
    Writer->>Writer: Validate grid, types, policies and canonical order
    Writer->>Files: Stage, fsync and verify data bytes
    Writer->>Files: Publish data, then completed manifest last
    Replay->>Files: Verify manifest and every referenced data byte
    Replay->>Replay: Validate selection, cursor and actual intersection
    Files-->>Replay: Checked lazy original observations
```

Publication makes one completed local archive readable. Replay validates it fully before
projection; neither path invokes a vendor runtime or invents observations outside history.
