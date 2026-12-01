# ADR-0039: We preserve process captures with verified manifests

- **Status:** Accepted
- **Date:** 2026-12-01
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT17, RT28

## Context

Physical runs require a licensed workstation and may have numerical differences. Replay
must reuse their actual values exactly without that workstation. Synthetic generation must
also preserve values across chunks and unrelated point additions, with no opaque vendor or
numerical RNG state crossing application boundaries. These are distinct repeatability needs.

The user selected the simple heated-vessel/feed/pump approximation as the portable reference
process during G4 chat review. Its ten-channel profile is frozen in the execution spec;
it is explicitly distinct from the physical distillation model.

## Decision

Store small bounded private captures as canonical JSON Lines with a hash-verified completion
manifest published last. Use counter-addressed native normal draws for the synthetic profile,
and preserve actual physical results rather than regenerate them during replay.

## Alternatives considered

| Option | Reproduction | Complexity | Outcome |
|---|---|---|---|
| Canonical JSONL and final manifest | Exact stored values and visible integrity | Standard-library implementation for bounded fixtures | Selected |
| Existing Parquet writer | Efficient columnar storage | Adds another schema/adapter path to the initial proof | Defer until measured need |
| Re-run AVEVA on every replay | Depends on solver/runtime/session | Requires the licensed host | Rejected |
| Treat file existence as completion | Cannot distinguish partial/corrupt output | Small but incorrect publication contract | Rejected |
| Opaque mutable RNG snapshots | Partition-sensitive unless carefully preserved | Serializes implementation-specific state | Counter-addressed innovations selected |

## Consequences

- The spec fixes schema-1 filenames, canonical row order/encoding, hashes, capture identity,
  limits and cursor binding. Metadata identifies the original generation backend explicitly.
- Data files are staged and verified before the completed manifest is published. Readers
  revalidate integrity/counts/coverage; this is not a multi-file filesystem transaction.
- Diagnostics retain observed timing and owned-run identity separately. They are excluded
  from canonical capture identity so paths and wall time do not alter logical reproduction.
- A valid short replay reports actual history and end-of-history. It never tiles values,
  silently interpolates or claims new physical generation.
- Synthetic innovations use SHA-256 counter keys and Box-Muller mapping; pure dynamics
  consume native draws. Point-collection changes do not alter existing point/driver keys.
  Equality is scoped to the declared supported interpreter/environment.
- Synthetic state carries numerical history; replay cursors carry immutable capture identity.
  AVEVA snapshots remain a separate external capability.
- Private truth separation, unsafe-path rejection and unchanged consumer bytes remain
  mandatory. Generated models/data and vendor code stay out of Git. Windows ACL inheritance
  is documented honestly; this work is not a new authorization service.
- Revisit the format only after measured storage/throughput needs justify another adapter;
  never weaken provenance or completion semantics as a performance shortcut.

## Diagram

```mermaid
flowchart LR
    S["Verified source batches"] --> D["Staged canonical data"]
    D --> H["Counts and hashes checked"]
    H --> M["Completed manifest published last"]
    M --> R["Read-only exact replay"]
    S --> X["Separate execution diagnostics"]
```

The logical capture becomes readable only after integrity checks and manifest publication.
Execution diagnostics follow a separate path and do not redefine capture identity.
