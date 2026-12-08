# Tasks · 005 · Portable process time series with optional AVEVA

> Approved with spec.md and plan.md at G4. Checkbox changes alone do not invalidate G4.
> Build only the individually approved current card on its feature branch; a person merges.

## Tasks

- [x] T01 · Add source-request smoke and representative invalid mapping/time/capability checks with AC markers. *(SPEC-005-B01; plan step 1; card 01)*
- [x] T02 · Implement native contracts, policy/time mapping, explicit source selection and small ports; wire only reusable factories. *(SPEC-005-B01; plan step 1; card 01)*
- [x] T03 · Update source architecture/README/teaching explanations, run deterministic/item verification and deliver card 01 PR. *(SPEC-005-B01; plan step 1)*
- [x] T04 · Add recorded-boundary capability smoke and unavailable/timeout checks; prepare the separately selected real smoke. *(SPEC-005-B02; plan step 2; card 02)*
- [x] T05 · Implement optional runtime/session isolation and owned-copy preparation; pursue actual step/restore and sensor inventory with documented remedies. *(SPEC-005-B02; plan step 2; card 02)*
- [x] T06 · Retain permitted actual traces/live evidence, update setup/deployment/teaching docs, verify and deliver card 02 PR only with honest physical results. *(SPEC-005-B02; plan step 2)*
- [x] T07 · Add analytic response/gain and seeded chunk/restore smoke for the frozen reference profile. *(SPEC-005-B03; plan step 3; card 03)*
- [x] T08 · Implement counter draws, pure delayed recurrence, ten typed channels, concurrent private labels and native continuation. *(SPEC-005-B03; plan step 3; card 03)*
- [x] T09 · Run the required 24-hour seeds/partition checks without vendor assets, update model/teaching docs, verify and deliver card 03 PR. *(SPEC-005-B03; plan step 3)*
- [x] T10 · Add private capture/replay round trip and representative corruption/path/cursor/history-end checks. *(SPEC-005-B04; plan step 4; card 04)*
- [x] T11 · Implement bounded canonical JSONL/manifest publication, integrity validation and exact read-only replay. *(SPEC-005-B04; plan step 4; card 04)*
- [x] T12 · Update data-model/README/teaching explanations, run deterministic/item verification and deliver card 04 PR. *(SPEC-005-B04; plan step 4)*
- [x] T13 · Add recorded pilot and representative stalled/rollback/incoherent-step checks; prepare separate actual repeatability test. *(SPEC-005-B05; plan step 5; card 05)*
- [x] T14 · Implement confirmed physical capture and two input changes; run the one-hour pilot twice from the verified baseline with frozen tolerances. *(SPEC-005-B05; plan step 5; card 05)*
- [x] T15 · Preserve actual measurement/trace evidence, update physical protocol/teaching docs, verify and deliver card 05 PR without substituting fallback output. *(SPEC-005-B05; plan step 5)*
- [x] T16 · Add portable CLI/end-to-end smoke, explicit installation-root validation and unavailable-physical outcome checks. *(SPEC-005-B06; plan step 6; card 06)*
- [x] T17 · Implement source commands, lazy factories, safe summaries and separate portable/live acceptance outcomes; pass the installation root explicitly without persisting it; verify portable Compose invocation. *(SPEC-005-B06; plan step 6; card 06)*
- [x] T18 · Complete same-card architecture/root/component/teaching documentation, sync, verify and deliver card 06 PR. *(SPEC-005-B06; plan step 6)*

## Loop limits

Keep the repository default: deterministic verification after each task, with a stop and
request for help after three consecutive failing runs on the same task. Use focused smoke
checks while iterating; do not bypass gates, AC markers or the quality suite.

Safe troubleshooting attempts do not authorize blind repeat of a timed-out SDK mutation.
Confirm its outcome/owned state before retrying. If a real physical prerequisite remains
blocked, follow the plan's reviewed portable-progress contingency; never mark it passed.
