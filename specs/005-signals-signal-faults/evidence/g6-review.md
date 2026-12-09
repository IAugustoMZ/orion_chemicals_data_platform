# Independent G6 review, 2026-12-08

Reviewed merged commit `d9dbd59` against the approved dossier 005 spec. The review session
did not implement the six cards. Baseline `5312dc9` is the approved design checkpoint;
the aggregate changes comprise 126 files, 11,707 insertions and 142 deletions.

## Harness transition

Fetched origin and confirmed PR #50 merged `4fe70c2` into main. Ran
`poetry run sdd item merged 005 06`, which reported `card 06: merged (4fe70c2)`.
Created `spec/005-signals-signal-faults` from `origin/main`, retaining the harness-written
progress update. `poetry run sdd status 005` then showed G0-G5 passed, G6 pending and
G7 blocked. No approval was run or edited. No G7 artifact was drafted.

## Independent checks

Ran these focused checks through Poetry on Windows; they supplement the existing G5 run.
No new coverage claim or fresh licensed acceptance is inferred. The full-day acceptance
tests and licensed tests were not rerun. No SDK or model connection was made.

```powershell
poetry run pytest tests/tssource/test_source_contract.py tests/tssource/test_aveva_capture_safety.py tests/tssource/test_aveva_capture_recordings.py tests/tssource/test_process_source_invocation.py -k 'not full_day' --no-cov -q
poetry run pytest tests/tssource/test_process_capture.py tests/tssource/test_aveva_capture.py tests/tssource/test_aveva_capture_wiring.py tests/tssource/test_aveva_session_safety.py tests/tssource/test_aveva_owned_model.py tests/tssource/test_aveva_runtime.py --no-cov -q
poetry run pytest tests/tssource/test_synthetic_source.py -k 'not full_day' --no-cov -q
```

| Run | Outcome |
|---|---|
| 1: contracts, safety, recordings and CLI | 60 passed, one full-day case deselected, 15.50 s |
| 2: capture/replay, physical orchestration, wiring and owned sessions | 61 passed, one skipped, 131.67 s |
| 3: synthetic focused checks | 18 passed, three full-day seed cases deselected, 9.77 s |

Total: 139 passed, one skipped, four deliberately deselected. The skipped check requires
unprivileged symlink creation, which this Windows host does not permit. The recorded Linux
delivery checks cover the POSIX case; this review does not claim to rerun it on Windows.

## R1: distinct physical experiments share event IDs

Used `pilot_request` and the explicitly nonphysical `FakePilot` from
`tests/tssource/test_aveva_capture.py` with the production `CaptureAveva` operation.
Executed the first request, then used `dataclasses.replace` to shift request origin,
experiment end, window and contract time basis by one day before executing a fresh fake
session. Compared the returned label IDs and intervals. No vendor call was made.

| Observation | First experiment | Second experiment |
|---|---|---|
| UTC origin | 2026-01-01T00:00:00+00:00 | 2026-01-02T00:00:00+00:00 |
| Flow input ID | `aveva-pilot-v1:FC1.SP:60` | `aveva-pilot-v1:FC1.SP:60` |
| Temperature input ID | `aveva-pilot-v1:TC2.SP:120` | `aveva-pilot-v1:TC2.SP:120` |
| Logical intervals | First UTC day | Second UTC day |

Actual outcome: different intervals, identical IDs. The approved contract states that
event identity derives from profile/fixture event, affected points, origin, parameters
and logical timing, excluding seed, chunks, paths and owned-session UUID. A correction
should meet that contract and preserve identical-rerun equality. This is a blocking G6
finding, not evidence of failed numerical physical repeatability.

## R2: an event outside requested history overflows the calendar

Invoked the actual CLI through `typer.testing.CliRunner`:

```powershell
poetry run tssource source capture --origin 9999-12-31T23:50:00Z --seconds 1 --seed 17 --out .cache/g6-005-calendar-repro
```

Actual runner outcome: exit code 1, exception type `OverflowError`, message
`date value out of range`, empty CLI output and no output directory created.
The requested one-second interval is representable. Synthetic label generation attempts
to construct a later fixed event before checking whether it belongs to that interval.
The production command would expose an unhandled exception rather than its bounded error
contract. A correction should skip or clip irrelevant events using relative bounds before
constructing datetimes, with a CLI regression for representable calendar-edge requests.

## Proposed corrective scope

One corrective card can address R1 and R2 within the existing approved source contract:

1. Derive physical event IDs from canonical logical inputs and test both stable identical
   reruns and distinct origins/bindings/timing. Keep stored existing captures readable.
2. Make synthetic event inclusion/clipping safe at calendar limits, with CLI tests for a
   valid short request and a truly unrepresentable requested interval.
3. Update the guide and validation record; prove the correction through ordinary AC-marked
   tests and item verification before a human merges its PR.

The card must be refined and approved by mentor and mentee before governed files change.
No implementation, accepted spec, completed-card approval or verification digest was edited
to accommodate these findings. No new technology or architecture decision is proposed.

## Documentation checks

`poetry run sdd sync` updated the root README and dossier index to show G5 passed and G6
pending. `poetry run sdd check` exited 0 with nine pre-existing warnings in dossiers
000-004 and no finding for dossier 005. It does not detect or resolve R1/R2.
`git diff --check` passed. `poetry run mkdocs build --strict --site-dir
.cache/g6-005-review-site` exited 0 and built the documentation in 28.48 seconds.
Existing plugin notices and informational navigation messages did not fail the strict build.
The final documentation edits only record these completed outcomes.
