# AVEVA factual physical recordings

These JSON files contain permitted factual results of our licensed G2 capability experiments:
native channel names/types/units, solver times/status, ten numerical channel values and
provenance fingerprints. The user approved retaining these minimal results on 2026-12-01.
No vendor code, equations, model files, library files or licence material is included.

- `aveva_observed_frames.json` retains a real one-second advance and the ineffective ordinary
  revert as a negative regression. Unneeded scenario names/descriptions are omitted; observed
  execution statuses are preserved.
- `aveva_observed_metadata.json` retains observed model-kind/name inventory and the selected
  ten channels' native metadata. Model-variable counts are not sensor counts.
- `aveva_observed_restoration.json` retains the successful production probe's two real
  step/restoration cycles, source identity and raw private-report fingerprint.
- `aveva_observed_runtime.json` retains actual runtime/SDK/assembly/source-library/code
  identities. A portable regression recomputes the physical adapter's code fingerprint;
  changing that code requires fresh live evidence, not a manually substituted checksum.
- `aveva_observed_pilot.json` retains accepted one-hour pilot contracts, reproduction
  inputs and separately measured two-run results from 2026-12-04. Each
  `aveva_observed_pilot_run_N.json` contains that actual run's native read sequence and
  confirmed inputs, without its local paths or owned session ID. Each file is below one MiB.
  The recorded regression checks the current capture-code fingerprint before using them.

SDK loading and physical execution remain separately selected live tests. A portable pass
proves current mapping/check behaviour against these results, not that CI ran the simulator.
Private raw evidence locations and acceptance limits are recorded in the dossier's
[validation log](../../../specs/005-signals-signal-faults/validation.md).

The secret scanner's exact checksum findings are reviewed false positives: they are recomputed
SHA-256 fingerprints of explicit files/code/manifests, not credentials. Their baseline entries
do not disable a detector or exempt arbitrary future hexadecimal values.
