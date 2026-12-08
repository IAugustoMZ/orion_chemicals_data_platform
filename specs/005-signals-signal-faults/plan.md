# Implementation plan · 005 · Portable process time series with optional AVEVA

> Approved with spec.md and tasks.md at G4. No implementation before that gate.

## Approach

Build one approved backlog card per branch and PR. Establish typed contracts, then pursue
the licensed capability proof before broad physical export. Deliver the portable source and
private capture/replay independently. Keep each card test-first with a few smoke scenarios,
representative failure cases and the required acceptance-duration/seed checks. Do not mistake
portable green tests for physical success. Numerical and file contracts are fixed in spec.md;
changes to those contracts require re-review before implementation.

The first source card depends on dossier documents being committed, reviewed and merged so
`item next` can branch from current main. Use the commit-review skill before that commit;
never bypass hooks or merge the document/card PR as an agent. Card approval is separate from
G4 and belongs to both reviewers for the current card text.

## Steps

| Step / card | Work and proof | Behaviours |
|---|---|---|
| 1 / 01 | Add source-request smoke/invalid-input tests; implement immutable models, point/policy/time mapping, capability checks and explicit selection; update architecture/teaching docs | B01 |
| 2 / 02 | Add portable recorded-session smoke/failure tests; add the isolated optional runtime adapter; perform real connection, owned-copy initialization, metadata inventory and step/restore proof; record meaningful troubleshooting | B02 |
| 3 / 03 | Add noiseless response and seeded chunk/state smoke; implement the frozen ten-channel profile, counter draws, pure recurrence/history and separate labels; run the 24-hour fixed-seed comparisons without vendor assets | B03 |
| 4 / 04 | Add capture/replay round trip and representative integrity/path/cursor cases; implement streaming private canonical store and verified manifest publication; prove exact replay and honest history end | B04 |
| 5 / 05 | Add recorded physical-pilot and stalled/incoherent-step cases; implement confirmed one-second capture, two concurrent inputs, private diagnostics and two real baseline runs | B05 |
| 6 / 06 | Add portable command smoke/unavailable-AVEVA and explicit installation-root validation; wire the approved source commands lazily and separate physical/portable acceptance summaries; verify normal container operation | B06 |

Use `poetry run pytest` for the current focused files, then the existing deterministic suite
and `poetry run sdd item verify 005 NN`. Stop after three consecutive failed verifications
on the same task. A red test-first check is useful feedback, not permission to bypass G5.
Keep user updates frequent during the long physical run; bounded process sessions permit
polling without restarting a still-running operation.

### Physical preparation and troubleshooting

1. After G4/card approval, use Poetry to add/install the optional Windows dependency pin and
   its lock. Keep ordinary installs/images free of the optional group. Do not use global pip.
2. Use the explicitly provided vendor SDK root. If only the installed ZIP is available,
   extract approved SDK assets locally under an ignored private directory such as
   `.cache/aveva-sdk/10.0.1/`; validate contained paths before extraction and record its hash.
   This is local setup, not a vendored package. No licensing files may be inspected.
3. Use the normal licensed APS application on this Windows host. An unavailable session is
   an actionable prerequisite diagnostic; do not start a new persistent host platform service.
4. Snapshot the original/open-session inventory before mutation. Parse the owned-copy XML
   with unsafe constructs rejected; replace only its top-level simulation name; preflight
   the unique name before importing. Verify returned owned identity before any writes.
5. Follow the documented G2 Process/Pro 1 → solve → FluidFlow/solve → Dynamics path. Check
   status and activities after every operation. The shipped snapshots are not dynamic.
6. Query actual native variable metadata and specifications. Start with the ten candidates
   in spec.md; record justified roles and actual units. An unavailable variable or ambiguous
   unit is a reportable mapping issue, not a reason to invent a sensor or guessed conversion.
7. Create/revert the owned dynamic baseline twice; step/read coherently and export prepared
   private artifacts. Preserve exact code/model/settings identifiers for the proof.
8. On failure, record the operation, hypothesis, known time/status, remedy and result. Try
   documented bitness/runtime/assembly/session/library/initialization/dt/snapshot remedies
   within the spec. Wait for confirmed outcome before retries or cleanup. Never call global
   session-close or substitute another backend. Escalate an actual unresolved prerequisite.

### Portable-progress contingency

The user authorizes portable progress if physical work is genuinely blocked after investigation.
The current `sdd item next` selects the first unmerged card, so a blocked 02 cannot simply be
skipped and 06 cannot be arbitrarily opened before an unfinished 05. Do not edit progress or
claim a blocked proof passed. Propose a reviewed card reorder/split when that situation actually
arises, preserving the physical objective and ACs. Normal delivery follows steps 1-6.

### Recordings and acceptance evidence

Use the current adapter against permitted recordings from actual capability/pilot runs for
portable AC-marked regressions. Keep live tests explicitly selected without AC markers;
otherwise their skip would fail the existing verifier in ordinary CI. Both real proof and
portable regression are needed. Store only permitted minimal original traces, never vendor
code/models/credentials. Record code/model/settings/build identifiers, expected versus actual
results and a private raw-evidence location. Changed adapter/model inputs invalidate matching
live proof. If distribution permission prevents portable records, report the constraint and
review the proof arrangement; do not invent traces or weaken the harness.

Select live runs explicitly with `--aveva-live --aveva-sdk-root PATH --aveva-model PATH`.
Register the `aveva_live` marker and options through the ordinary pytest configuration;
default tests skip live functions before any vendor import. AC markers remain only on
portable regressions, so skips do not falsely satisfy the card verifier.

## Files to create or change

All paths here are planned; implementation may split a module for the repository size limits
without changing its contract. No listed governed path has been changed at this phase.

| Layer / place | Planned files | Card |
|---|---|---|
| Domain | `src/tssource/domain/process_source/{model,mapping,capabilities,capture}.py` and package initializers | 01/04 |
| Domain | `src/tssource/domain/process_source/synthetic/{profile,dynamics,state}.py` | 03 |
| Application | `src/tssource/application/{process_source,source_selection}.py` | 01 |
| Application | `src/tssource/application/aveva_capabilities.py` | 02 |
| Application | `src/tssource/application/synthetic_source.py` | 03 |
| Application | `src/tssource/application/capture.py` | 04 |
| Application | `src/tssource/application/aveva_capture.py` | 05 |
| Application | `src/tssource/application/run_process_source.py` | 06 |
| Infrastructure | `src/tssource/infrastructure/aveva/{runtime,session,recording}.py` | 02/05 |
| Infrastructure | `src/tssource/infrastructure/signal_draws.py` | 03 |
| Infrastructure | `src/tssource/infrastructure/process_capture.py` | 04 |
| Interfaces / wiring | `src/tssource/interfaces/cli/app.py`, `src/tssource/bootstrap.py` | 06; reusable factories may arrive earlier |
| Optional dependency | `pyproject.toml`, `poetry.lock`; no public simcentralconnect dependency | 02 |
| Portable tests | `tests/tssource/test_{source_contract,aveva_capabilities,synthetic_source,process_capture,aveva_capture,process_source_invocation}.py` | Respective cards |
| Selected live tests | `tests/tssource/integration/test_{aveva_capability_live,aveva_capture_live}.py` | 02/05 |
| Live test selection | `tests/conftest.py` options and `pyproject.toml` marker registration; no harness-check changes | 02 |
| Permitted test traces | `tests/tssource/fixtures/process_source/` with no proprietary models | 02/05 |
| Existing protection checks | Extend relevant import/layer, CLI/privacy and container checks only as needed | Respective cards |
| Architecture docs | `docs/architecture/README.md`, `docs/architecture/deployment.md`, ADR index/statuses | Respective cards |
| Product docs | Root/component README, `docs/learn/glossary.md`, dossier teaching guide | Every card |
| Runtime | Existing Compose service/container supports portable commands; no new service/port/image required | 06 verification |

## Rollback

Revert the affected human-merged card/document commit through the normal reviewed workflow.
No database or production schema is migrated. Preserve original models and accepted captures;
mark incompatible artifacts unusable rather than editing their content. Uninstalling the
optional Poetry group does not affect portable use. Inspect and close only confirmed owned
idle sessions; unknown-running operations require diagnosis, not blind deletion or global close.
Generated SDK/model/capture files stay in ignored local directories and are never recursively
removed without checking the exact owned paths.

## Risks during the build

| Risk | Early signal | Response |
|---|---|---|
| Vendor dependency/runtime incompatibility | Load/assembly/type error in the first probe | Diagnose documented paths; reviewed version change if pin is unsuitable |
| Model cannot initialize or sample at 1 s | Failed status, adaptive-step mismatch, incoherent batch | Inspect model/guide and actual time; keep acceptance pending rather than alter the grid silently |
| Baseline does not restore sufficient state | Two-run difference exceeds frozen tolerance | Diagnose state/history and export semantics; no tolerance retuning |
| Required field/unit not resolved | Query/specification check fails | Review the actual ten-channel mapping and preserve its fingerprint |
| Tests accidentally depend on vendor host | Clean container/import smoke fails | Correct dependency boundary; do not install proprietary assets in CI |
| Platform-specific private file behaviour | Windows/POSIX publication smoke differs | Honor the declared local truth/ACL boundary and fixed completion semantics |
| Recording/asset usage restrictions | No permitted regression fixture | Report and review the proof arrangement before claiming the card complete |
| Capability card blocks item flow | First-unmerged rule refuses another card | Reviewed reorder/split; never edit progress or misstate proof |
| Scope contracts need revision | Implementation needs different units/targets/limits | Stop that change, revise the spec first and renew G4 as required |

No financial or throughput budget is inferred. Time and file/row bounds in spec.md constrain
each operation; actual durations/sizes are measured and reported, not projected as capacity.
