# tssource · global plant data generator

Component of dossier [003](../../specs/003-tssource-skeleton-spike/spec.md) (child of umbrella
001). Card 01 delivered the package skeleton; card 02 added `tssource bench`.

| Layer | Folder | Holds |
|---|---|---|
| domain | `domain/` | pure rules, plant profiles and `TssourceError` |
| application | `application/` | use cases, ports, immutable `Settings` |
| infrastructure | `infrastructure/` | adapters (numpy, pyarrow, files) |
| interfaces | `interfaces/cli/` | the Typer command line |
| root | `bootstrap.py` | the only place that wires |

```bash
poetry install --with tssource          # once
poetry run tssource --help
poetry run tssource time-table --site us-gulf-coast --date 2024-03-10
poetry run tssource plant build --seed 42 --out data/ts_source
poetry run tssource catalog build --seed 42 --out data/ts_source
docker compose up -d --build tssource   # provision the bind mount first
docker compose run --rm tssource --help
docker compose run --rm tssource bench --format parquet --seconds 60 --out /data/ts_source/parquet
```

## Persistent Docker output

The [005 execution contract](../../specs/005-signals-signal-faults/spec.md) approves a future
`source` command group with a synthetic default, optional physical capture and exact replay.
Those commands are not implemented yet. Existing commands below remain the runnable interface;
follow the dossier's individually approved cards before attempting the physical SDK proof.

On rootful Linux with the default UID mapping, provision a fresh output directory with
`sudo install -d -m 0755 -o 10001 -g 10001 data/ts_source`. If Docker already created the
directory, inspect its contents and ownership before changing them. For an empty directory,
`sudo chown 10001:10001 data/ts_source` updates only that directory. With a user namespace,
grant write access to the host identity mapped to container UID 10001.

Verify write access and build both fixtures at the default bind mount:

```bash
docker compose exec -T tssource test -w /data/ts_source
docker compose exec -T tssource tssource plant build --seed 42
docker compose exec -T tssource tssource catalog build --seed 42
```

## Throughput benchmark

`bench` writes events through one serialiser (`jsonl-gzip`, `jsonl` or `parquet`) for `--seconds`
of wall time, deletes its scratch file and leaves `bench.json` (version 1: events per second as
mean, p50, p95, p99 and minimum, events, CPU seconds, peak memory, floor, bottleneck). It exits 3
and names the bottleneck stage when the mean is below 25,000 events/s. Measured results: see
[ADR-0028](../../docs/architecture/decisions/0028-writer-choice-after-the-throughput-spike.md).

Settings come from `TSSOURCE_SEED`, `TSSOURCE_OUT`, `TSSOURCE_MODE`, `TSSOURCE_START`,
`TSSOURCE_END` and `TSSOURCE_SPEED_FACTOR`. Exit codes: 0 success, 1 not implemented or a
handled error, 2 usage, 3 benchmark floor missed.

`time-table` is a read-only civil-time diagnostic. It prints all local top-of-hour values for a
site and date, their explicit `ok`, `ambiguous`, or `gap` outcome, retained UTC candidate(s), and
offset(s). A gap retains the requested wall-clock value and shows the first valid UTC instant;
a repeated hour shows both UTC candidates. The date must use ASCII `YYYY-MM-DD`. Invalid dates
and dates that would put any row outside the UTC calendar range exit with code 2 before printing
the table.

Brazil, the US Gulf Coast, and Belgium use their declared IANA zones. The fictional China and
India sites use fixed offsets of `+08:00` and `+05:30` for every supported date. In-process callers
can get the shared `TimestampCodec` from `tssource.bootstrap.build_timestamp_codec()`. It handles
six source forms, preserves the original value and its source zone or offset on decode, and raises
`ValueError` for an invalid or inexact conversion. ISO-offset input accepts `Z`, signed offsets
such as `+05:30` and `+0530`, and representable fractions on explicit seconds such as
`+00:00:00.5`. Invalid fields such as `+00:60` and shortened fractions such as `+00:00.5` raise
`ValueError`. Both offset-free formats require a declared site.
See [the time contracts](../../specs/001-timeseries-source/plan.md#time-contracts).

## Private plant fixture

`plant build` prints the path to `OUT/truth/plant.json` after writing it. The seed must be a
nonnegative integer. Omitted options use `TSSOURCE_SEED` (42) and `TSSOURCE_OUT` (`data/ts_source`).
The file is deterministic for a given seed and locked version. It is restricted evaluation
material. Keep it under an operator-owned destination and use one writer per destination.
Inside the container, use `--out /data/ts_source` under the existing writable bind.

The UTF-8 JSON contract has `schema_version` 1 and `generator` set to `tssource`. The ordered
collections are `sites`, `areas`, `equipment`, `instruments`, `control_loops`, `streams`,
`drivers` and `inventory`. IDs link equipment to areas, points to equipment, loop roles to
points, and streams to equipment. A driver is a shared influence in one area. Each inventory
row gives the observed point count for one site and scan class.

Each point declares its measurement, engineering range, canonical unit, data type and scan
class. Intervals are 1, 5, 10, 30, 60, 300 or 900 seconds for periodic classes and JSON `null`
for lab and report-by-exception points. See [the topology diagram](../../docs/architecture/README.md#32-private-plant-inventory)
and the [approved contracts](../../specs/004-plant-tag-catalogue/plan.md#contracts-and-data).

The writer stages a complete file before replacing the previous version and sets mode `0600`
on Linux. It refuses symlinks at `truth/` and `truth/plant.json`. A generation or write failure
exits 1 with a diagnostic on stderr and empty stdout. Invalid arguments or settings exit 2.

## Tag catalogue generation

`catalog build` uses the same seed and destination options as `plant build`. It rebuilds the
plant in memory and prints two paths after both exports succeed.

| Path under `--out` | Access | Contents |
|---|---|---|
| `catalog/tags.parquet` | Consumer | Site code, current name, descriptor, reported unit, data type, scan class, nullable expected interval in seconds, and the `tssource` marker |
| `truth/tag_key.parquet` | Evaluator | Site and current name key, plant IDs, canonical data, naming tier and variations, hold-out flag, old alias and replacement time |

Both files record `schema_version=1` in Parquet metadata. The private file has mode `0600`
on Linux. Use the [approved contracts](../../specs/004-plant-tag-catalogue/plan.md#contracts-and-data)
for exact column names, types and nullability.

Use one writer per destination and wait for exit 0 before reading or sharing the files.
The writer rejects symlinks at the fixed child directories and target files. If either stage
fails, the command exits 1 with empty stdout and leaves the previous pair intact. Staging and
publication diagnostics name the operation and the fixed filename on stderr. If replacement
is interrupted after the consumer file is replaced, rerun with the intended seed and output
directory to restore the matching pair.

In-process callers can use `build_catalogue_builder(seed).build(plant)` from the composition
root to derive the current catalogue records and the private reference together. Build the
plant with the same explicit seed for repeatability. Both sets of rows use the
`(site_code, original_name)` key, including when that name is deliberately repeated at different
sites. The consumer fields include source metadata and the original point's sampling policy.
The reference contains plant IDs, canonical names and units, naming variations, rename history,
and the hold-out site. See the [version 1 naming convention](../../docs/architecture/tag-naming-convention.md).

## Process-source contracts

Card 01 of dossier 005 provides an in-process contract, interface version 1. Card 03 adds
the portable concrete generator below; card 06 exposes source probe/capture/replay commands.
`resolve_backend(None)` selects `synthetic`;
`aveva` and `replay` require explicit selection. `SelectProcessSource` validates against a
declared contract/capabilities before constructing the selected lazy factory. Adapter failures
propagate; there is no automatic fallback.

`domain/process_source` contains immutable requests, points, UTC/time metadata, native values,
private labels, provenance and explicit native/session/cursor continuation. Application ports
are `ProcessSource.execute` and `CaptureStore.commit/read`. Bootstrap wires synthetic
generation and private capture/replay. Contract imports perform no SDK initialization or
file access. The source command examples below use these same operations.

Requests use half-open UTC windows, a positive integer microsecond grid anchored to the logical
origin, unique source-scoped point IDs and backend-specific inputs. Reference-v1 supports a
one-second grid. Limits are at most 32 points, seven days, two million evaluated samples,
one operation and 3600 instants per batch. A source may tighten these limits. Logical
experiment size, rather than only the current slice, is checked before execution.

Source declarations expose owner, interface/version, fields, identity, time basis, bounds,
sampling policy and generated/recorded history. Raw seconds, milliseconds, microseconds or
minutes map to UTC at microsecond resolution while retaining their raw value/unit. Original
periodic/exception/lab policies survive grid evaluation; lab/exception expected intervals
remain null. Explicit plant binding requires a known ID and matching equipment, unit and type.

Clean samples contain point metadata, UTC/raw time, typed finite value and validity. Legitimate
process-change labels are separate private data. Provenance distinguishes requested/effective
backend from generation origin: synthetic has seed/profile, physical has model identity and
no synthetic seed, replay retains its original generator and capture digest. Results distinguish
requested from actual coverage and retain lazy native sample iterables. Producers validate
rows; capture storage reconciles consumed counts before accepting a capture.

Run the concise contract smoke checks with:

```bash
poetry run pytest -q tests/tssource/test_source_contract.py --no-cov
```

See the [architecture](../../docs/architecture/README.md#34-process-source-contracts) and
[approved execution contracts](../../specs/005-signals-signal-faults/spec.md).

## Portable reference process

### Source command workflow

Generate a fresh private capture and replay its available history with the existing CLI:

```bash
poetry run tssource source capture --origin 2026-01-01T00:00:00Z --seed 17 --out data/ts_source/example-day
poetry run tssource source replay --capture data/ts_source/example-day/truth/process-capture
```

Capture defaults to synthetic, reference-v1, 86,400 seconds and a one-second grid. Seed
precedence is explicit `--seed`, then `TSSOURCE_SEED`, then 42. An omitted `--out` selects
a unique child under `TSSOURCE_OUT` (default `data/ts_source`). Explicit output must be fresh.
Replay accepts a run root or its `truth/process-capture` folder, optional UTC `--start`,
positive `--seconds`, and repeated `--point ID`. Its source is read-only.

Both commands return JSON metadata: operation/status, requested/effective/original backend,
profile/model and content identities, seed/versions, counts, requested/actual coverage and
private paths. Sample rows and process-label payloads are not printed. A request beyond
available history returns `end_of_history` and exit 0. Invalid typed options return exit 2;
unavailable/failed/incomplete operations and corrupt captures return exit 1.

Run the portable commands in the existing Compose service after building its image:

```bash
docker compose build tssource
docker compose run --rm tssource source capture --origin 2026-01-01T00:00:00Z --seed 17 --out /data/ts_source/example-day
docker compose run --rm tssource source replay --capture /data/ts_source/example-day
```

On the licensed Windows host, explicitly select the trusted SDK package and installed model:

```powershell
poetry run tssource source probe --backend aveva --model INSTALLED_G2_SIMX --sdk-root SDK_PACKAGE_PARENT --out FRESH_PROOF_DIR
poetry run tssource source capture --backend aveva --prepared FRESH_PROOF_DIR --sdk-root SDK_PACKAGE_PARENT --installation INSTALLED_APS_ROOT --origin 2026-01-01T00:00:00Z --out FRESH_PILOT_DIR
```

Probe derives the APS root from the explicitly selected installed example model. Capture
requires `--installation`; its runtime/library fingerprints must match the prepared proof.
The local installation path is never added to prepared metadata. Physical capture runs the
existing two one-hour pilots and reports each run plus the measured comparison.
The top-level capture identity, counts and history describe `run-1`; the `runs` array gives
both capture identities and their separate measurements. Physical capture rejects
explicit seed/profile and durations other than 3,600 seconds. Synthetic/replay reject
physical-only options. Failed physical requests require a new explicit request to choose
another backend.

The `acceptance` summary has separate `portable` and `licensed_physical` outcomes. Portable
capture/replay reports physical `not_run`, including replay of a physical-origin archive.
Only a newly completed real probe/pilot reports licensed physical acceptance. Default test
skips and recorded regressions do not establish a fresh physical run.

Card 03 exposes `bootstrap.build_synthetic_source()` through Python, and card 06 supplies the
source CLI. Install the ordinary `tssource` Poetry group. No optional vendor group,
model, host connection or accepted capture is needed. Run the acceptance checks with:

```bash
poetry run pytest tests/tssource/test_synthetic_source.py --no-cov -q
```

The callable interface uses the native request/result contract:

```python
from datetime import UTC, datetime, timedelta
from tssource.bootstrap import build_synthetic_source
from tssource.domain.process_source.inputs import SyntheticInputs
from tssource.domain.process_source.model import BackendKind
from tssource.domain.process_source.request import SourceRequest
from tssource.domain.process_source.synthetic.profile import ReferenceProcessProfile
from tssource.domain.process_source.time import TimeWindow

origin = datetime(2026, 1, 1, tzinfo=UTC)
points = tuple(c.point.id for c in ReferenceProcessProfile().channels)
request = SourceRequest(
    BackendKind.SYNTHETIC,
    origin,
    origin + timedelta(hours=24),
    TimeWindow(origin, origin + timedelta(hours=1)),
    1_000_000,
    points,
    SyntheticInputs(seed=17),
)
source = build_synthetic_source()
result = source.execute(request)
assert sum(1 for _ in result.samples) == 36000
```

To resume, retain `result.continuation`, keep the origin, experiment end, seed and grid,
and replace the execution window with the next adjacent interval. Pass that state as the
second argument of `source.execute`. State is native and immutable; no opaque RNG snapshot
or pickled object is needed. Result samples can be iterated again with identical values.
They are emitted by instant then canonical profile order, regardless of read-selection order.

The frozen `reference-v1` table describes feed flow, its controller/setpoint, pump pressure,
vessel level/temperature/pressure, concentration, integer running mode and boolean level alarm.
It supplies a shared mean-reverting influence and independent per-channel variation. A shared
step at seconds [900,2700) overlaps the flow-setpoint step [1800,3600). Their private labels
are emitted in the slice containing each onset, with full logical intervals clipped to the
experiment. Concatenate labels from successive slices; never attach them to value samples.

Only synthetic values are clipped to their declared engineering bounds. The one-second grid
evaluates every selected channel; it does not change a periodic_5s policy into periodic_1s,
or invent an expected interval for lab/exception channels. Generated history is declared as
such, with no existing-capture history. The profile is a reference approximation, not the
physical AVEVA model. [Streaming decision](../../docs/architecture/decisions/0041-stream-synthetic-values-from-native-state.md)

## Private capture and exact replay

Card 04 provides `build_capture_writer(output)` and `build_capture_replay(capture)` through
Python. The writer consumes an existing native generation result. It requires a fresh run
directory; an existing accepted or failed run is never silently overwritten. Choose a new
output for each attempt. To preserve the `result`, `origin` and `points` from the portable
example above:

```python
from pathlib import Path
from tssource.bootstrap import build_capture_writer, build_capture_replay
from tssource.domain.process_source.inputs import ReplayInputs
from tssource.domain.process_source.model import SourceOperation

output = Path(".cache/capture-demo-001")  # Must not already exist.
reference = build_capture_writer(output).execute(result)
replay_request = SourceRequest(
    BackendKind.REPLAY,
    origin,
    origin + timedelta(hours=6),
    TimeWindow(origin, origin + timedelta(hours=6)),
    1_000_000,
    points,
    ReplayInputs(reference.capture_id),
    SourceOperation.REPLAY,
)
replayed = build_capture_replay(output).execute(replay_request)
assert replayed.status.value == "end_of_history"
assert replayed.sample_count == 36000
assert sum(1 for _ in replayed.samples) == 36000
```

The example captures the first hour of the logical experiment. Requesting six hours cannot
create five more hours: the result declares only its actual one-hour history. The original
generation backend, model/profile/hash, effective seed and scan policies remain unchanged.
Replay returns native typed observations; it does not invoke a generator or vendor runtime.
Its local query limits are the approved source-operation bounds, independent of original
generation/extraction caps. The manifest retains those original source limits unchanged.

```text
capture-demo-001/
  truth/process-capture/
    samples.jsonl
    process-labels.jsonl
    manifest.json
    execution.json
```

Samples use canonical UTC/point-ID ordering. Labels are a separate private projection and
retain original event identity, scope, intervals and application times. The completed
manifest reconciles source/request/provenance, actual history, counts, state identity and
both data-file hashes. Its content ID excludes its own ID; diagnostics such as local paths,
write duration, throughput and attempt identity live only in `execution.json`.

The writer verifies private staged bytes before publishing the manifest last. The reader
checks the whole archive before exposing samples, then reopens only the checked regular
file version. It rejects missing completion, corruption, partial grids, wrong types/units/
policies, unsafe paths and excessive sizes. Label metadata is bounded by the 2 MiB metadata
cap; JSONL rows are limited to 16 KiB and the complete archive to 512 MiB. New POSIX private
directories/files use 0700/0600; Windows retains user-controlled ACL inheritance. No new
authorization service or multi-file filesystem transaction is claimed.

To resume a replay slice, keep its returned continuation and the same capture, selected
point set, origin, logical end and grid. Start the next window at its next absolute logical
position. Reordering point IDs is allowed; changing the point set rejects that cursor.
Private labels are emitted once in the slice containing each onset. A new query starting
after an event onset does not re-emit that label as active-event context. A captured subset
cannot expose another originally declared source point that has no recorded rows.

Run the portable capture/replay acceptance group with:

```bash
poetry run pytest tests/tssource/test_process_capture.py --no-cov -q
```

See [ADR-0042](../../docs/architecture/decisions/0042-verify-captures-before-streaming-replay.md)
and the [module map](../../docs/architecture/README.md#342-private-capture-and-replay).
The licensed one-hour physical pilot is described below; the source workflow above exposes it.

## Confirmed AVEVA capture

Card 05 adds the explicit Python operation `run_aveva_capture(sdk_root, installation,
prepared_folder, output, origin)`. It requires a completed, current capability proof from
`run_aveva_probe`; it does not discover SDK paths or substitute portable data. The probe
closes only its confirmed idle owned model after exporting the accepted baseline.

The pilot restores a fresh owned copy twice. Each run records exactly 3,600 solved instants
in [0,3600), at one-second spacing across the ten reviewed channels. At second 60 it assigns
`FC1.SP = 15000 kg/h`; at second 120 it assigns `TC2.SP = 120 C`. The SDK receives explicit
engineering units and readback confirms each change at its requested source instant.
Stored samples retain the discovered native units, with separate private intervention labels.

Each run uses the existing canonical capture format at `OUT/run-N/truth/process-capture/`.
Private model copies, native frames, failures and measurements live under
`OUT/truth/aveva-pilot/`. The pair's `report.json` is published only after the frozen numerical
comparison passes; it is separate from either capture's content identity. Failed attempts
retain diagnostics and do not publish a completed partial capture. The 1,800-second pilot
deadline bounds each run; a busy activity flag permits only bounded read polling.

Run the licensed proof separately, with the normal desktop open and explicit trusted paths:

```powershell
poetry run pytest tests/tssource/integration/test_aveva_capture_live.py --aveva-live --aveva-sdk-root SDK_PACKAGE_PARENT --aveva-model INSTALLED_G2_SIMX --no-cov -s
```

The default portable suite skips this licensed test. Its outcome and private evidence path
are recorded in [validation](../../specs/005-signals-signal-faults/validation.md).
The current-code test passed on 2026-12-04: both runs produced 36,000 samples in less than
1,800 seconds each, with a maximum observed value difference of 0.0. Exact replay of the
first actual capture also passed in isolated Linux without any vendor import. These are
results for the declared G2 fixture, not general industrial-capacity or solver guarantees.
The source commands above expose this operation on the licensed Windows host.
[Capture decision](../../docs/architecture/decisions/0043-confirm-physical-capture-before-publication.md)

## Optional AVEVA capability proof

Card 02 provides `bootstrap.run_aveva_probe` and an explicitly selected licensed integration
test. Card 06 exposes it through `source probe`. Portable imports and normal CI do not load .NET
or require the proprietary SDK. Install the optional Windows dependency through Poetry:

```powershell
poetry install --with docs,tssource,aveva
```

Use the matching trusted local SDK 10.0.1 package parent containing `simcentralconnect/`
and `setup.py`. Extract the licensed toolkit locally, outside Git, with archive-path checks.
Do not install a public package with a similar name. Start the normal licensed APS application;
the adapter does not start a service or change licensing configuration. The first target is
64-bit Python 3.11.9, Python.NET 3.0.5 and the installed .NET Framework runtime.

For the installed G2 detailed-engineering example, run this explicitly selected live test
after assigning the two paths to your local trusted assets:

```powershell
$sdkRoot = (Resolve-Path '.cache/aveva-sdk/10.0.1/ScriptingInterface/packages/simcentralconnect').Path
$model = Join-Path $env:LOCALAPPDATA 'SimSci/SimCentral/Data/SimCentral Examples/Simulations/G2 - Deethanizer Detailed Engineering.simx'
poetry run pytest tests/tssource/integration/test_aveva_capability_live.py --aveva-live --aveva-sdk-root $sdkRoot --aveva-model $model --no-cov -q -s
```

The test derives the installation root only from this explicitly selected installed example
tree. It prints a fresh private evidence directory under `.cache/aveva-runs/`. Default test
collection skips this live function; that skip is not physical acceptance and carries no AC
marker. Portable AC regressions use permitted factual recordings separately.

The probe initializes an owned G2 copy through Process, FluidFlow and Dynamics. It confirms
only reviewed required values without changing their numbers, verifies native units and a
one-second step, then creates a durable `orion-initial` baseline. Two real steps must advance
time by one second and restore time plus selected values at the frozen tolerance. Original,
SDK, library-source and adapter-code hashes are checked again before acceptance.

| Mapped channels | Role | Verified native unit |
|---|---|---|
| `FC1.PV`, `FC1.SP` | Feed measurement and setpoint | `kg/s` |
| `FC1.OP` | Feed controller output | `fraction` |
| `TC2.PV`, `TC2.SP` | Temperature measurement and setpoint | `K` |
| `TC2.OP` | Temperature controller output | `fraction` |
| `PC1.PV`, `PC1.OP` | Pressure measurement and controller output | `kPa`, `fraction` |
| `LC1.PV`, `LC2.PV` | Level measurements | `fraction` |

These are five ideal measurement channels, two setpoints and three controller outputs.
They are ten mapped signals, not ten independent sensors or proof of plant-wide coverage.
The one-second policy describes this capture namespace, not industrial arrival frequencies.

`prepared.simx`, `bindings.json` and completion metadata `prepared.json` remain private.
Vendor models/code and raw failed-attempt exports never enter Git or container images.
Metadata declares actual time/status, versions, hashes and selected-state coverage limitations.
Installed library source hashes and loaded library names are reported separately; they do not
establish universal native solver-state reproducibility. A failure retains `failure.json` when
an output directory exists, stops only owned work when needed and never switches backend.

The observed snapshot naming remedy is explained in
[ADR-0040](../../docs/architecture/decisions/0040-verify-durable-owned-dynamic-baselines.md).
The one-hour physical pilot with overlapping inputs and exact replay has separate acceptance
evidence, described above.
