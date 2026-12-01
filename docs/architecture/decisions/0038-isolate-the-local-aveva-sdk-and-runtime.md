# ADR-0038: We isolate the local AVEVA SDK and runtime

- **Status:** Accepted
- **Date:** 2026-12-01
- **Dossier:** specs/005-signals-signal-faults
- **Requirements:** RT02, RT17, RT28

## Context

The installed product and SDK are 10.0.1. The vendor Python interface wraps .NET Framework
assemblies. Python 3.11.9 64-bit and a .NET Framework runtime are present, but neither
assembly loading nor a licensed connection has been proven. Other machines must generate
and replay data without this proprietary package or any remote host dependency.

The shipped detailed-engineering models are saved in Process mode. Their existence and
snapshots do not establish a dynamic baseline. The installed G2 scenario documents a
Process/FluidFlow/Dynamics initialization sequence and two useful controller inputs.

During G4 chat review the user selected the documented 15,000 kg/h feed-controller and
120 C reboiler setpoints, at experiment seconds 60 and 120, and retained owned copies and
diagnostics after failed attempts. Terminal approval of the execution contract is pending.

## Decision

Load the trusted local SDK only through an explicitly selected physical adapter, using an
optional Windows Python.NET dependency and an owned-copy lifecycle. Initialize and verify
a dynamic baseline before accepting physical stepping or pilot samples.

## Alternatives considered

| Option | Portability | Physical execution | Outcome |
|---|---|---|---|
| Optional Python.NET and external SDK root | Portable path has no vendor imports | Uses matching locally documented interface | Selected |
| Vendor assets in the repository/image | Requires redistribution entitlement and larger supply chain | Would not make Linux run the Windows solver | Rejected |
| Fake a public simcentralconnect dependency | Breaks clean installation | No verified public package source | Rejected |
| Global pip installation | Untracked environment | Conflicts with Poetry rule | Rejected |
| Community compiled MCP bridge | Python/version and transport coupling | Does not prove our dynamics/capture path | Deferred |

## Consequences

- Initial physical target is 64-bit Python 3.11.9, `pythonnet==3.0.5` in an optional
  Windows-marked `aveva` group, and vendor SDK 10.0.1. The Poetry lock pins transitives.
  Later incompatibility requires evidence and a reviewed dependency/spec change.
- The SDK package is an external trusted input. Unpack the approved toolkit into a private
  local directory if necessary, load from its package root and record hashes; never commit
  proprietary package/model files or bypass Poetry with a global installer.
- Explicit netfx initialization precedes clr import. Root discovery and adapter construction
  happen only on the physical path. Portable imports/help/tests never probe the installation.
- Unique owned model names and pre/post inventories protect originals and unrelated sessions.
  Reject collisions, restrict writes to declared inputs and never use global close operations.
- The G4 spec fixes preparation, metadata query, baseline, deadlines, coherent read protocol,
  initial pilot and numerical comparison. A dispatch boolean is not completion.
- Native snapshots are external state with measured coverage; no universal Python solver
  serialization is promised. Retain prepared private artifacts for the two-run pilot.
- On timeout, diagnose the owned operation and confirm stopping before retry or cleanup.
  A failure does not authorize automatic fallback or a fabricated sample.
- Try documented compatibility/library/initialization remedies before reporting a proven
  external blocker. Portable progress may continue without closing the physical goal.

## Diagram

```mermaid
flowchart LR
    P["Portable source operations"] --> C["Native source contract"]
    E["Explicit physical request"] --> A["<img src='https://cdn.simpleicons.org/python/3776AB' width='28' height='28'/><br/>Python netfx adapter"]
    A --> V["<img src='https://www.aveva.com/content/dam/aveva/images/logos/aveva/header-logo.svg' width='64' height='28'/><br/>AVEVA<br/>owned model session"]
    A --> C
```

The portable path never initializes the adapter. An explicit physical request creates
an owned external session and converts verified results into the same native contract.
