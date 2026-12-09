# Validation · 005 · Portable process time series with optional AVEVA

> Written during **Phase 5 · Build** and **Phase 6 · Validate**; approved with the teaching
> guide at **G6 · Approved for merge** (both of us approve). Reviews are independent: the
> reviewer is not the agent or person that built the change.
> How to fill this file: [lifecycle, phase 6](../../harness/lifecycle.md#phase-6-validate).

## Verification (G5)

On 2026-12-08, fetched `origin/main` at `d9dbd59` (PR #50) and confirmed that
card 06 commit `4fe70c2` is an ancestor. Recorded the merge using
`poetry run sdd item merged 005 06`; all six cards are now merged. The resulting
`poetry run sdd status 005` reports **G0-G5 passed, G6 pending, G7 blocked**.
No approval or verification record was edited by hand. G6 is not ready: the independent
review below found an event-identity contract violation and a calendar error-path defect.

The card 06 delivery candidate passed all ten checks through `poetry run sdd verify 005`
in Linux with Python 3.11 and Poetry 2.3.4. The suite reports 567 passed, two explicitly
skipped licensed tests, and 89.05% total coverage (85% required). Card 06 is verified.
The merge prerequisite was pending at delivery and is satisfied at this review checkpoint.
Existing actual card 02/05 licensed evidence remains separate from this portable run.

The remaining paragraphs in this section retain the historical per-card verification results.
Card 01 passed `poetry run sdd item verify 005 01` in Linux: all ten checks passed and
the harness recorded the card as verified. Total test coverage is 94% (85% required).
The 19 focused source-contract checks pass on both Windows and Linux. This verifies the
native contract/selection card only; no concrete generator or physical feasibility is claimed.
At the design checkpoint, G0-G4 passed and all implementation cards still awaited their
individual approvals. Dossier/whitespace checks and the strict documentation build passed
apart from the eight pre-existing warnings in dossiers 000-004.

Card 02's final licensed production test passed on 2026-12-02 in 74.24 seconds. It connected
to the normal APS session, inventoried ten native channels, advanced two one-second steps,
restored the named dynamic baseline twice and checked original/session isolation. Its private
evidence is `.cache/aveva-runs/live-d9c447ff21b1/`. The current adapter fingerprint is recorded
in `prepared.json` and the permitted runtime fixture; a portable test recomputes it.
This is capability acceptance, not the later one-hour pilot or exact capture/replay proof.
Card 02 passed `poetry run sdd item verify 005 02` in isolated Linux on its first run:
all ten deterministic checks and AC1-AC6 passed, with 88% rounded total coverage. The harness
records card 02 as verified. Dossier G5 remains pending for the remaining cards.

Card 03 passed `poetry run sdd item verify 005 03` in isolated Linux on its first run:
AC1-AC8 and all ten deterministic checks passed. Total branch coverage rounds to 88%
(85% required). The harness records card 03 as verified; cards 01/02 are already merged.
This proves the portable reference generator, not a physical pilot or complete dossier G5.

Card 04 initially passed `poetry run sdd item verify 005 04` in isolated Linux on its first recorded
run: AC1-AC8 and all ten deterministic checks passed. Total branch coverage rounds to 89%
(85% required); capture/replay modules have 88% branch-aware coverage. The harness records
card 04 as verified. Commit review then found and corrected an extraction-limit inheritance
gap in local replay; final verification is repeated below. Cards 01-03 are merged; dossier
G5 remains pending for cards 05/06.

The final corrected card 04 version passed `poetry run sdd item verify 005 04`: AC1-AC8,
all 40 capture cases and all ten deterministic checks passed. Total suite coverage remains
89%. This is the delivery version, including independent local replay limits, handled lazy
I/O failures and preservation of source intervention context.

Card 05's actual current-code licensed test passed on 2026-12-04 in 3,140.36 seconds.
Two fresh one-hour baseline runs each produced 36,000 samples and two confirmed overlapping
inputs. They completed in 1,537.14 and 1,544.844 seconds, within the 1,800-second per-pilot
limit. The frozen analog protocol passed with maximum observed difference 0.0; both accepted
captures have the same canonical identity in this experiment. This is an observed result,
not a promise of universal bitwise solver reproducibility. All three permitted-recording
regressions passed, covering AC1/AC2/AC4/AC5/AC6/AC7; representative failure cases cover AC3.
`poetry run sdd item verify 005 05` passed on its first full run in isolated Linux:
all seven ACs and all ten deterministic checks passed. The suite collects 542 tests,
with the two licensed tests explicitly skipped in the portable profile; total coverage
rounds to 89% (85% required). The harness records card 05 as verified. Dossier G5 remains
pending for the complete merged six-card build.

## Code review

Independent review on 2026-12-08, in a session that did not implement the cards, against
the current approved spec and the six-card changes from design checkpoint `5312dc9`
to merged `d9dbd59`: 126 files, 11,707 insertions and 142 deletions. A diff against current
main alone would omit the implementation because all six PRs have already merged.

| ID / severity | Location | Finding and consequence | Required correction / status |
|---|---|---|---|
| R1 / blocking | `src/tssource/application/aveva_capture.py:125` | Physical event IDs contain only the fixed pilot name, variable and relative second. Two accepted pilots on different UTC dates emit identical IDs for different logical interventions. This violates the approved event-identity contract (origin, affected points, parameters and logical timing), and can collapse distinct events when their private labels are combined. | Derive IDs from canonical logical event inputs, excluding owned-session UUID and output path. Preserve IDs for identical reruns; distinguish changed origins, bindings and logical intervals. Add an AC-marked regression. Open; no code changed during review. |
| R2 / should fix before G6 | `src/tssource/domain/process_source/synthetic/identity.py:43` | Label generation adds fixed 900/2700-second event offsets before determining whether the event occurs in the requested history. A valid one-second request at `9999-12-31T23:50:00Z` passes CLI bounds validation but raises an unhandled `OverflowError`, producing no handled diagnostic. | Decide event inclusion/clipping using relative bounds before constructing datetimes, and verify handled behavior at calendar limits. Add a CLI regression. Open; no code changed during review. |

[Review evidence](evidence/g6-review.md) contains reproduction steps and actual outcomes.
R1 must be resolved before a G6 approval review. R2 should be resolved in the same bounded
corrective card. Existing approved contracts suffice; neither finding authorizes weakening
the spec or rewriting completed-card progress. A corrective card needs its own reviewed text
and both content-bound approvals before governed changes on its feature branch.

Checked and found sound in the inspected paths: explicit selection has no automatic fallback;
continuation validates configuration and position; capture reconciles complete grids and raw
time; replay validates stored content before reporting success; fixed physical tolerance
is independent of observations. Modules and public operations have explanatory docstrings.
Existing passing tests do not cover R1 or R2, illustrating the limit of deterministic G5.

## Architecture review

The inspected domain/application/infrastructure/interface split matches the approved source
boundary. Small Protocols separate generation, capture storage and owned SDK sessions;
bootstrap wires adapters and keeps vendor imports lazy. Streaming capture/replay and native
continuation avoid a universal simulator interface. SDK calls, XML handling and filesystem
publication remain outside domain/application code. File splits extend the planned module
names without introducing a new service or runtime.

Compared the module map and source tree, CLI/component README, deployment page against
`compose.yaml`, ADR index and teaching guide. ADRs 0033 and 0035-0044 are Accepted;
0034 is superseded and 0032 remains deferred. No architecture decision is introduced by
this review. Existing diagrams are retained; documentation consistency is checked below.
Corrected stale teaching-guide checkpoint text and exercise instructions during review.
No separate blocking architecture finding; R1 remains a contract defect.

## Security review

| STRIDE row | Independent inspection / verification | Outcome and limit |
|---|---|---|
| Spoofing | Explicit runtime roots, prepared model/mapping/baseline hashes, runtime identity comparison, capture identity and cursor binding; safety and recording regressions | Passed selected checks. Hashes establish integrity within the trusted local boundary, not signatures. |
| Tampering | XML DTD/entity rejection; strict canonical JSON, native types, complete grids and file-version stamps; capture corruption tests | Passed selected checks. Original vendor assets remain external. |
| Repudiation | Separate requested/confirmed physical input timing and provenance; recorded-pilot regressions and event-identity reproduction | Input confirmations are retained, but R1 leaves logical event identity nonconforming. No platform audit guarantee claimed. |
| Information disclosure | Private truth filenames, separate value/label types, metadata-only CLI projection and unchanged consumer-catalogue boundary | Selected privacy/path checks passed. POSIX modes and inherited Windows ACLs follow the local experimental boundary. |
| Denial of service | Byte/row/work caps, bounded coherent reads and unknown-outcome handling; representative safety cases | Passed selected checks. R2 leaves a calendar error unhandled. This is not a new capacity or load test. |
| Elevation of privilege | Owned-name scoping, fixed setpoint allowlist, no global close, retained unknown-run diagnostics; session/owned-model tests | Passed selected checks. No licensed mutation or original model was accessed in this review. |

No new credential, endpoint, dependency or permission is introduced by these documentation
changes. The existing G5 dependency/security/secrets checks passed at delivery; this review
does not claim a fresh vulnerability audit. RT01 industrial access, RT35 least privilege and
RT36 credential protections remain constraints, not newly completed requirements.

## Functional validation

Independent regression runs use Poetry on Windows and `--no-cov` because they are focused
review checks, not a replacement G5/coverage run. The expensive full-day tests and licensed
tests were not rerun; their accepted delivery evidence remains above. No simulator connection
was needed. Exploratory reproductions deliberately use native fake physical values and do
not establish physical acceptance.

| Behaviour or RT | How validated | Result |
|---|---|---|
| B01 / RT02 / RT17 | `test_source_contract.py`: typed source declarations, policy/null intervals, identities, limits and selection-before-side-effects | Passed independent focused run. |
| B02 / RT02 / RT28 | Capability/runtime/owned-session regression checks; inspected current-code recorded proof and prepared-input validation | Portable checks passed; licensed capability result is retained delivery evidence, not rerun. |
| B03 / RT17 / RT28 | `test_synthetic_source.py` excluding full-day cases: analytic responses, delays, hidden dependencies, state validation and label separation | Focused results recorded in review evidence; calendar exploration reproduced R2. Full-day seeds 17/29/43 rely on delivery evidence. |
| B04 / RT02 / RT17 / RT28 | `test_process_capture.py`: exact content replay, schema/integrity/path failures, policy preservation and actual-history boundary | Independent regression outcome recorded in review evidence. |
| B05 / RT02 / RT17 / RT28 | Native orchestration, recorded-pilot, safety and wiring tests; two-date event-identity exploration | Existing regression checks pass; R1 reproduces. Actual two-hour pair evidence remains the separate 2026-12-04 licensed run. |
| B06 / RT02 / RT28 | `test_process_source_invocation.py` excluding full-day case: real short capture/replay, defaults, errors, help and vendor-free import | Passed independent focused run; calendar error path remains open under R2. |
| RT02 verification | Source contract fields checked against recorded native channel metadata and capture/replay examples | Owner, fields, source IDs, time, policy and history are explicit. R1 limits event identity acceptance. |
| RT17 verification | Periodic, lab and report-by-exception metadata through source-contract/replay checks | Expected intervals remain nullable; evaluation count is not a completeness denominator. |
| RT28 contribution | Inspected declared grid/count/history and original physical elapsed/byte measurements; selected capture/replay checks | Fixture measurements only. Full capacity spreadsheet, industrial accuracy and scale remain out of scope. |

## Documentation upkeep

Reviewed under `commit-review` and `write-teaching-guide`. This review changes documentation
and records a merge through the harness; it adds no implementation decision or diagram.

- [x] Existing ADRs and index reflect the implemented decisions; no new ADR needed for review findings.
- [x] Architecture module map, runtime diagrams and deployment boundaries reviewed against code/Compose.
- [x] Generated README/status/traceability: sync updated README and dossier index; check exited 0 with nine existing warnings in dossiers 000-004 and none in 005.
- [x] Component README and CONTRIBUTING reviewed; no new interface or contributor workflow introduced.
- [x] All fourteen teaching-guide sections exist without placeholders; stale invocation/G5 text corrected and open findings explained.

G6 remains pending despite documentation completion: a green machine gate does not resolve
the independent review findings. The learning path adds approved chapters at G6, so chapter
005 is not listed as approved yet. Final documentation-check results are in the review evidence.

## Build log

2026-12-09, corrective card 07 preparation: mentor and mentee approved the revised G2
backlog structure and the exact card 07 text at their terminals. Confirmed through
`sdd status 005` (G0-G4 passed, G5 pending for 07) and `sdd item status 005 07`
(approved by both). The card keeps both corrections together, preserves legacy archive
IDs and requires fresh licensed evidence before delivery. No governed implementation
has changed. Publishing the approved documentation/review records on the specification
branch is the prerequisite for `sdd item next` to create the feature branch from main;
a person merges that documentation PR. Architecture, deployment and existing ADRs remain
unchanged because this preparation adds no implemented component or contract.

2026-12-04, card 05: both reviewers approved the refined physical-capture card and the
harness confirmed G4 passed before implementation. Recorded card 04's merge from PR #48
through `sdd item merged`, then opened the card 05 branch through `sdd item next`.

Added the capture-specific native session port/use case, verified preparation loader,
owned capture adapter, fixed two-input schedule, canonical store wiring and independent
physical-rerun comparison. The one-hour request has 3,600 instants and 36,000 samples;
raw physical values/policies remain unchanged and labels remain separate. Same-card
documentation includes ADR-0043 and the architecture/component/teaching explanations.

| Meaningful attempt | Observed result | Remedy/result |
|---|---|---|
| Initial local endpoint check | SDK loaded; normal desktop endpoint was absent | User opened the licensed application; read-only connection then passed with no open models |
| First current-code pilot | Fresh capability preparation passed; capture rejected a busy activity flag after a step acknowledgement | Retained diagnostics and incomplete native frames; no accepted capture. Added bounded read-only busy polling without redispatching the step |
| Failed-attempt release preflight | Previously failed owned ID was no longer in the open inventory | No export/close was dispatched; retained original attempt files |
| Revised current-code pilot | Fresh capability preparation passed; the 1,800-second pilot deadline was reached at solver second 3,093, with both inputs confirmed at 60/120 | Retained 3,101 observed frames including boundary checks; owned idle confirmed; no completed capture |
| Optimized current-code pilot | Removed the duplicate activity/status precheck; the coherent reader still requires idle/solved status and brackets values with source time | Both one-hour/36,000-sample baseline runs passed in 1,537.14/1,544.844 seconds; frozen repeatability passed with maximum observed difference 0.0 |

Private first-attempt evidence is `.cache/aveva-runs/pilot-8d81f31d158a/` and its full
test log is `.cache/card05-live-first.log`. Revised evidence is under
`.cache/aveva-runs/pilot-b166add2fbdd/`, with log `.cache/card05-live-second.log`.
The permitted runtime recording was refreshed only from the completed revised capability
proof after checking its actual adapter digest against current code. This refresh does
not establish one-hour physical acceptance. Focused orchestration/boundary checks and
Linux-target strict typing passed; final portable suite and item verification are pending.

The initial full Linux suite passed 533 tests with two explicitly skipped licensed tests,
87.09% branch-aware coverage, in 864.03 seconds. Later wiring/deadline tests are included in
the final verification. The optimized implementation's 26 focused checks, lint and strict
Linux-target typing passed. Each coherent SDK request now receives the remaining read/pilot
budget through `BoundedCalls`; native progress records every 300 simulated seconds stay private.

Strict documentation initially failed on four existing links in dossiers 003/004 on both
Windows and Linux. The user explicitly authorized the prepared link-only repair and separate
004 reapproval. Applied direct repository links for the two Compose references and lockfile,
plus a benchmark evidence index. `sdd status 004` confirms G4 is now stale; dossier 005's
approved spec/card text is unchanged. No approval record was edited. The exact new code-checksum
scanner finding was recomputed from current code and matched to a completed capability proof
before updating its existing false-positive entry; no detector/threshold was weakened.

The optimized attempt is `.cache/aveva-runs/pilot-a90bc6872b7b/`, with complete first-run
capture under `capture/run-1/` and private measurements under `capture/truth/aveva-pilot/`.
Its first run contains 36,000 samples, two separately confirmed inputs at seconds 60/120,
9,018,407 sample bytes, 1,494 label bytes and 6,630 manifest bytes. Measured throughput is
23.4201 samples per wall-clock second over the complete run, including its owned lifecycle
and publication. This is fixture evidence, not a plant-capacity projection.

An isolated Linux replay of that actual accepted physical archive passed: all 36,000 rows
and two labels were returned, the re-encoded sample hash matched exactly, and neither `clr`
nor `simcentralconnect` was imported. The host archive was mounted read-only; the SDK/model
cache was hidden and the host virtual environment read-only. Final numerical repeatability
passed after the second actual baseline run. The repaired strict Linux documentation
build passed with no link warnings.

The completed pair report is `capture/truth/aveva-pilot/report.json`; the full selected test
log is `.cache/card05-live-third.log`. Both runs have the same accepted capture identity,
recorded in the permitted pilot metadata fixture. Public records contain only native frames,
confirmed inputs and reproduction/measurement facts, split by run below the one-MiB file
limit. The checksum baseline review recomputed actual code, SDK, model, mapping, baseline,
archive, manifest and private-report hashes before accepting the exact scanner finding.
No proprietary asset is redistributed.

Final card 05 verification passed format, lint, strict types, all six import contracts,
full tests/coverage, Bandit, exact secret checks, dependency audit, harness consistency and
strict documentation. No full-verification failure occurred on this card. The Linux helper
used the unchanged lockfile, an isolated Poetry environment, a read-only host `.venv` and
a hidden private SDK/model cache. The temporary Linux pre-commit installation uses the same
configured gates; the original Windows hook is retained for restoration after the commit.

2026-12-03, card 04: both reviewers approved the refined capture/replay card before build.
Added native capture metadata, complete grid/label validation and capture/selection-bound
replay cursors. `WriteCapture`/`ReplayCapture` use the existing small `CaptureStore` port;
bootstrap alone wires the private store. The implementation separates strict native codecs,
bounded row streams, path safety, staging, publication and full read validation.

The writer consumes only complete original-source results, reconciles generation inputs
with provenance, canonicalizes at most one instant at a time, verifies staged bytes and
publishes the completed manifest last. Process-label metadata follows the approved 2 MiB
metadata cap, with separate 16 KiB row and 512 MiB archive caps. Native state is fingerprinted;
physical baseline identity is retained without serializing a runtime session handle.
Execution timing, write speed, local paths and attempt identity remain private diagnostics
outside the canonical capture ID. POSIX creation requests 0700/0600; Windows uses inherited
user ACLs. Reads reject redirects, nonregular/changed files, corruption and incomplete grids.

Replay verifies the whole archive before exposing stored observations. It preserves typed
values, original raw time, units, policy/null expectations, generation identity and separate
onset labels. Recorded contracts expose only captured points, not every point in the
original source declaration. Overlong/empty intersections report actual history and
end-of-history. Restored cursors reject another capture, selected set, logical bounds or
position, while accepting reordered selections and changed execution slice lengths.

Test-first collection failed on missing capture factories before implementation. The
expanded Windows focused run passed 26 tests and skipped one unmarked real-symlink test
because this host disallows unprivileged creation. Linux then passed all 36 focused cases
in 31.03 seconds, including real redirects and private modes; the final staged-byte
corruption regression passed separately. Independent rehashed corruption tests exercise
schema/type/time/policy/grid rejection rather than only detecting a checksum mismatch.
I/O and manifest-publication failures leave no accepted completion; sibling catalogue
bytes remain unchanged. Vendor imports and generator execution are explicitly forbidden
in replay tests. A native physical-origin metadata fixture is not licensed capture evidence.

The component README's native factory example also ran on Windows: it captured one hour
from a 24-hour logical experiment, requested six hours and returned exactly 36,000 samples
with end-of-history. Private output is `.cache/card04-readme-8e8ff9f7189c4a9db3d51c5736067d15/`.
Strict Linux types pass for 170 source files. ADR-0042, architecture/data-flow diagrams,
root/component READMEs, glossary and teaching guide describe the actual implementation.
Recorded item verification passed all ACs and ten checks on its first run; no full-verification
failure occurred on this card. All six layer contracts, security/secret scans, dependency
audit, consistency and strict site build passed. The existing eight dossier 000-004 warnings
remain. T10/T11 are complete. T12 remains open only for PR delivery: the same-card documents,
sync and implementation proof are complete. GitHub CLI is still unauthenticated, so the
pushed branch and exact PR text will be available for human publication if that remains so.

Commit review reproduced a valid six-hour local replay query failing when its original source
advertised one-hour generation limits. The new AC5 regression failed before the correction.
Replay now uses the already approved local query bounds while the manifest retains original
source limits unchanged. This corrects the promised short-history behavior without contacting
or loosening limits on the original source. Final recorded verification is repeated on this
version; the initial full-verification run passed and the focused regression found the gap.

Further error-path review reproduced two failing regressions: deleting a verified input
before lazy consumption raised raw `FileNotFoundError`, and a producer's explicit timeout/
unknown-outcome context was replaced by a generic storage failure. Lazy reads now map OS
failures to `SourceError`; producer errors with explicit operation/category/state propagate
unchanged and are retained as structured private failure diagnostics. This preserves the
intervention-before-retry contract without claiming a real licensed failure was run.
The intermediate verification was stopped so its proof would not be mistaken for the final
version. All three review regressions then passed together; final item verification follows.
The next verifier caught one overlong bootstrap module docstring introduced during upkeep.
That lint failure was corrected by wrapping the line, with no runtime change. The run was
replaced before repeating the expensive full suite; all format/lint/type prechecks must pass
on the unchanged final source before the final recorded verification.

Final verification completed successfully on the corrected source: format, lint, strict
types, six layer contracts, full tests/coverage, security, secrets, dependency audit,
consistency and strict documentation build all passed. The three reviewed edge cases are
covered by passing regressions. T10/T11 are complete; T12 awaits only PR publication.

2026-12-02, card 03: added the frozen ten-channel reference-v1 profile, exact delayed
first-order responses, shared/independent OU variation and SHA-256/Box-Muller innovations.
The application validates source/profile/grid/points, full logical work including hidden
dependencies and continuation before draws. Native immutable state carries eight response/
noise values and at most 21 driver values; configuration binding excludes slice/read order.
The result computes final state in a bounded prepass, then exposes a repeatable lazy sample
stream. Values retain native int/bool types and original policies; private labels are emitted
once at logical onset with clipped experiment intervals and seed-independent identities.

Test-first collection failed on the missing generator factory before implementation. The
first complete focused run passed 14 tests in 505.40 seconds on Windows, including all
three 24-hour seeds with one-hour/six-hour equality. The expanded focused failure-path run
passed 18 tests, with three full-day cases deselected, in 10.37 seconds in isolated Linux.
After observing the full-day cost, the draw adapter caches at most 128 immutable canonical
key prefixes; it preserves exactly the same full counter keys and never caches random state.
Final recorded item verification passed on this version on its first run; no full-verification
failure occurred. Strict typing (154 files), all six import contracts, lint/format, consistency
and the strict documentation build passed independently before the recorded run.

The Linux quality environment reuses the existing locked Poetry image, hides `.cache`
(including vendor SDK/models), and mounts the Windows virtual environment read-only. Local
project entry points were installed through Poetry only. No vendor installation, host
connection, physical rerun or capture is part of this card's portable proof. ADR-0041,
architecture/module/runtime diagrams, root/component READMEs, glossary and this teaching
guide describe the implementation. The existing eight dossier 000-004 warnings remain.

T07-T09 are complete. Commit `a1a405c` passed all configured commit hooks and was pushed.
A person published and merged [PR #47](https://github.com/IAugustoMZ/orion_chemicals_data_platform/pull/47).
Fetched `origin/main` contains merge commit `0248aa6` and the exact implementation commit.
`poetry run sdd item merged 005 03` confirmed that ancestry and recorded card 03 as merged.
GitHub CLI remains unauthenticated; publication and merge were human actions, not agent
approvals. Card 04 remains the next separately reviewed and approved card.

2026-12-02, card 02: implemented the optional native capability port and SDK adapter, with
trusted local package/assembly roots, explicit netfx selection, owned identities and bounded
task waits. The portable source path imports no proprietary runtime. Python.NET 3.0.5 belongs
to optional Windows group `aveva`; no vendor asset is in Git or an image.

The actual product reports `10.0.1+39ad5e6581047f9466ea2111a26488065ba83c61`, managed assembly
10.0.1.1532, SDK 10.0.1, Python 3.11.9 and netfx 4.0.30319.42000. The final live run used the
installed G2 Detailed Engineering example. `bindings.json` declares five ideal PV channels,
two setpoints and three controller outputs in actual `kg/s`, `K`, `kPa` and `fraction` units.
These ten signals do not establish ten physical sensors or broad plant coverage. Model-kind
counts distinguish equipment, controllers/transmitters and stream model instances.

| Meaningful attempt | Observed result | Remedy/result |
|---|---|---|
| Load matching SDK under netfx | Runtime loaded; absent endpoint prevented connection | Start/leave the normal licensed desktop running; connection succeeded |
| Import uniquely named XML using generic filename | SDK used the file stem as identity | Stop before further writes; make both filename and top-level identity unique and owned |
| Process to FluidFlow initialization | Required values became unconfirmed | Discover exact flags/units; confirm only 18 allowlisted existing values unchanged |
| Cross-mode invariant restoration | SDK rejected snapshot/current-mode mismatch | Do not retry; use documented required-value confirmation on the owned copy |
| Native Dynamics step | Actual time advanced 0 to 1 with ten coherent finite values | Verified at the one-second grid; no interpolated or synthetic rows |
| SDK snapshot rename/revert | Client name and acknowledgement did not establish exported name or restored time | Native unrenamed snapshot restored; durable owned-export naming/reimport then passed as `orion-initial` |
| First production coherent read | Solved acknowledgement preceded idle | Add explicit bounded idle wait; production probe then passed |
| Final endpoint recheck | Desktop endpoint stopped; no model call dispatched | User confirmed the normal desktop running; final current-code proof passed |

The final production probe `.cache/aveva-final-live-3.log` passed its live integration test
in 74.24 seconds. Its private directory contains `prepared.simx`, `bindings.json` and completed
`prepared.json`. Seven internal frame checks have actual times `0,0,1,0,1,0,0`; they represent
two step/restoration cycles, not seven independent time intervals. Both restorations satisfied
the frozen selected-value tolerance and exact baseline clock comparison. A snapshot at time
zero has no Trend history to load; this is not a claim of universal solver checkpoint coverage.

Original model, selected SDK/assembly/code and installed library-source assets were hashed
before and checked after the proof. Loaded library names are recorded separately; source
package hashes do not prove all repository definitions identical. The code fingerprint uses
normalized newlines and relative paths, scopes bootstrap to its physical probe function, and
includes the relevant native point/validation/frame contracts. Unrelated portable factory
changes do not invalidate it; physical code changes do.

The 36 focused portable AVEVA checks passed, with the separately selected live test skipped
by default. An isolated Linux run, with private SDK/model mounts hidden and Windows `.venv`
read-only, passed 449 tests and skipped the licensed test at 87.68% total coverage before the
final fingerprint regression was added. That run does not replace final item verification.
Windows strict Linux-target typing passed for 145 source files; six import contracts, Bandit,
format/lint and the strict docs build passed. Existing Windows `os.fchmod` baseline limitations
remain outside this card; full deterministic verification uses Linux.

The secret scanner flagged eight exact SHA-256 values in the permitted recordings. A local
audit recomputed them from the original model, SDK binding/assembly, installed source-library
package, current adapter code and raw probe reports before classifying them as false positives.
The standard baseline retains those exact reviewed entries with portable paths; no plugin,
entropy threshold or generic hexadecimal exclusion was changed. Raw review evidence remains
in `.cache/aveva-checksum-review.json`. No credential or licensing file was read.

Same-card upkeep includes ADR-0040, architecture/module and lifecycle diagrams, deployment
boundary, root/component READMEs, glossary and the teaching guide. T06 stays open until PR
delivery. The GitHub CLI remains unauthenticated after the user's earlier refusal to sign in;
the final handoff will provide a pushed reviewable branch and PR creation link.

Final card 02 verification: the standard item verifier passed format, lint, strict types,
all six architecture contracts, the portable full test suite/coverage, Bandit, secrets,
dependency audit, harness consistency and strict documentation build. It ran with vendor
SDK/model directories hidden and the host virtual environment read-only. Eight existing
dossier 000-004 consistency warnings remain; dossier 005 adds no consistency finding.
No consecutive full-verification failures occurred on this card. The configured
`pre-commit run --all-files` ran every hook: code/types/architecture, full tests, secrets,
guard, sync and consistency checks passed. Its only corrective change was normalizing four
JSON fixture files to LF, causing that formatting hook's first run to return 1. The corrected
fixtures and this delivery log are rechecked with the configured file hooks before commit.

2026-12-01, card 01: implemented native source contracts, explicit lazy selection and
role-specific Protocol ports, with AC1-AC7 smoke checks. Validation precedes factory
construction; source failures propagate without fallback. Existing plant policies and
explicit unit/type-compatible mappings are preserved. No vendor import, dependency change,
concrete source adapter, file publication or CLI command is introduced.

Verified using Python 3.11 in temporary Docker image `orion/005-quality:local`, with Poetry
2.3.4 and the unchanged lockfile (`poetry install --with docs,tssource`). The shared workspace
was mounted for `poetry run sdd item verify 005 01`; the Linux Poetry environment was isolated
under `/opt/poetry-envs`, with `POETRY_VIRTUALENVS_IN_PROJECT=false` and the host `.venv`
mounted read-only. Formatting, lint, strict typing, import contracts, full tests/coverage,
security, secrets, dependency audit, repository consistency and strict site build all passed.
The eight existing consistency warnings from dossiers 000-004 remain; dossier 005 adds none.

During initial container setup, Poetry detected and partially removed the Windows `.venv`
before the operation was stopped. Restored its locked dependencies through Poetry, then
reinstalled four packages with missing files after preserving their metadata in ignored
`.cache/005-env-repair`. The final installed-file audit found no missing files; focused tests,
strict Linux-target typing (128 source files) and the strict site build passed on the host.
The Linux check environment then used an explicit separate environment and read-only host
environment mount. Project dependency declarations and lockfile are unchanged.

Card 01 documentation upkeep covers ADR-0035's implementation note, the module/data/sequence
diagrams, root/component READMEs and this guide's actual code tour. Source commands and the
live AVEVA proof remain future work. T03 stays open until PR delivery; GitHub CLI sign-in was
declined, so delivery will provide the pushed branch and a PR creation link for the operator.

2026-12-01, design checkpoint `5312dc9`: ran the full pre-commit suite before publishing
the documentation branch. Windows strict mypy reports `os.fchmod` missing from `os` in
`src/tssource/infrastructure/plant_json.py:48` and `catalogue_parquet.py:144`. Both files
are unchanged from origin/main, whose source contains the same calls. This is a baseline
platform failure, not new process-source code. Do not silently change those writers in
the design PR. The full Windows test run completed with 373 passed and 22 failed, all failed
tests in the unchanged plant/catalogue CLI suites. Observed traces include unavailable
`os.fchmod`; no process-source implementation tests exist yet. `git diff origin/main --
src tests pyproject.toml poetry.lock` identifies only the component README, confirming
implementation/test/dependency files match main.

The separate `poetry run mypy --platform linux` diagnostic passed for 112 files. It does
not replace the failed Windows check. Formatting/lint, metadata, architecture, sync and
dossier hooks passed. The detect-secrets hook was rerun after the validation-log edit and
passed with no baseline change. The full Windows pre-commit result remains non-success.

Card 06 build checkpoint, 2026-12-08: G3/G4 and the current card text were approved by
mentor and mentee before implementation. The initial focused invocation group passed
15 tests, including the full 864,000-sample day, in 457.09 seconds on Windows. Additional
failure-forwarding, defaults and usage cases passed in focused runs. Linux-target strict
typing and all six import contracts passed. Compose capture/replay returned 600 original
samples with matching content identity and honest end-of-history for a six-hour request.
The runtime image contains no pythonnet, clr or simcentralconnect package.

Initial `sdd item verify 005 06` in the Linux Poetry container passed the marked acceptance
stage, formatting, lint, typing and architecture, but the full coverage test check exceeded
its 900-second harness limit. Security, secrets and dependency audit passed afterward.
This is the first failed verification attempt; it does not establish G5. The full-day test
was revised to compare every original value/policy directly with stored JSON rows and labels,
removing two redundant full-archive decoding passes. CLI replay still validates and consumes
all returned data. The declared 24-hour duration and 864,000-sample acceptance are retained.
The second `sdd item verify 005 06` completed successfully: all six acceptance criteria
and all ten deterministic checks passed, including the revised full-day coverage test.
Subsequent focused checks also passed for explicit replay selection/start and normalization
of missing prepared-metadata fields into a handled CLI error. A preliminary dossier G5 run
was interrupted when the shared backend resolver integration was finalized; a fresh run
then passed all ten checks on the frozen delivery code. It reports 567 passed, two skipped
licensed tests and 89.05% coverage in 792.09 seconds for the test check. `sdd status 005`
keeps overall G5 pending until the verified card 06 is merged. The final Compose image also
replayed the 600-sample smoke capture with unchanged identity and explicit end-of-history.

The first normal commit-hook run passed 566 tests and skipped the two licensed tests, but
failed one existing infrastructure test: commit-level `git -c user.name/user.email` settings
propagated into its temporary repository and replaced the fixture's expected identity.
Configured the author normally in the temporary container's global Git configuration so
repository-local fixture identities take precedence. The isolated failing test then passed.
The commit retry runs the complete unchanged hook set without per-command identity overrides;
no test, guard or gate is skipped.

## Review notes (optional)

_Nothing needed to approve. Add a line here (or use `--note` when approving) only for a
condition on the merge or a decision worth remembering._
