# Validation · 005 · Portable process time series with optional AVEVA

> Written during **Phase 5 · Build** and **Phase 6 · Validate**; approved with the teaching
> guide at **G6 · Approved for merge** (both of us approve). Reviews are independent: the
> reviewer is not the agent or person that built the change.
> How to fill this file: [lifecycle, phase 6](../../harness/lifecycle.md#phase-6-validate).

## Verification (G5)

The dossier's G5 is pending; `sdd verify 005` has not been run for the complete six-card build.
Card 01 passed `poetry run sdd item verify 005 01` in Linux: all ten checks passed and
the harness recorded the card as verified. Total test coverage is 94% (85% required).
The 19 focused source-contract checks pass on both Windows and Linux. This verifies the
native contract/selection card only; no concrete generator or physical feasibility is claimed.
At the design checkpoint, G0-G4 passed and all implementation cards still awaited their
individual approvals. Dossier/whitespace checks and the strict documentation build passed
apart from the eight pre-existing warnings in dossiers 000-004.

## Code review

TODO(sdd): Findings of the code review (correctness, readability, tests, docstrings) and how
each was resolved. Use the checklist in [quality.md](../../harness/quality.md#3-code-review-checklist).

## Architecture review

TODO(sdd): Does the diff match the spec's architecture impact and the plan's file list? Layer
rules kept? ADRs written? Diagrams updated with logos?

## Security review

TODO(sdd): The STRIDE rows of the spec, each verified or explained; secrets, permissions,
inputs, dependencies ([security.md](../../harness/security.md)).

## Functional validation

TODO(sdd): For each SPEC behaviour and RT, how it was validated (test name, manual check,
measurement) and the result. Exploratory findings go here too.

| Behaviour or RT | How validated | Result |
|---|---|---|
| | | |

## Documentation upkeep

TODO(sdd): Tick what was updated, per [architecture-upkeep.md](../../harness/architecture-upkeep.md).

- [ ] ADRs created or superseded
- [ ] Architecture pages and diagrams (with official logos)
- [ ] Root README (and `poetry run sdd sync` run)
- [ ] Component READMEs and CONTRIBUTING
- [ ] Teaching guide complete

## Build log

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

## Review notes (optional)

_Nothing needed to approve. Add a line here (or use `--note` when approving) only for a
condition on the merge or a decision worth remembering._
