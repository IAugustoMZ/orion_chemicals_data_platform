# ADR-0044: We pass the AVEVA installation root explicitly for physical capture

- **Status:** Accepted
- **Date:** 2026-12-07
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT17, RT28

## Context

The existing `run_aveva_capture` operation requires the installed APS root to fingerprint
runtime and library assets. The command contract provided only the SDK root and prepared
proof. Prepared metadata records identities and hashes without an installation path.
The revised G3 approach selects an explicit capture argument and retains the probe's
derivation from the explicitly selected installed example model's location.

## Decision

We require `source capture --backend aveva` to receive `--installation PATH` alongside
`--sdk-root` and `--prepared`. Each authorized workstation supplies its local installation
root, which must satisfy the existing runtime/library fingerprint checks before capture.

## Alternatives considered

| Option | Runtime selection | Prepared portability | Outcome |
|---|---|---|---|
| Explicit capture argument | Caller selects the installed APS tree | No local path in prepared metadata | Selected |
| Store path in prepared metadata | Capture relies on the probe workstation's path | Copied proof carries a potentially stale local path | Rejected |
| Search or infer installation | Depends on host layout and may select a different runtime | No reliable identity from the copied model path | Rejected |

## Consequences

- Physical capture callers provide one additional trusted local input.
- Prepared metadata needs no schema change; the installation path is never persisted there.
- Missing input is a usage error with exit 2. An unusable installation or identity mismatch
  produces a handled failure with exit 1 and no backend substitution.
- Synthetic and replay reject physical-only arguments and never probe this path.
- Revisit if a portable, verified installation identifier can replace a machine-specific root.
