<h1 align="center">Orion Chemicals Data Platform</h1>

<p align="center">
  <strong>From a data need to a verifiable solution, specified first, governed by people, executed by AI.</strong><br>
  A data platform for the Orion Chemicals case, built with <em>spec-driven development</em>:
  every change starts from the requirements, passes eight gates, and teaches how it was made.
</p>

<p align="center">
  <a href="#start-here">Start here</a> ·
  <a href="#how-work-happens">How work happens</a> ·
  <a href="#where-we-are">Where we are</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#whats-inside">What's inside</a>
</p>

<p align="center">
  <img src="https://cdn.simpleicons.org/python/3776AB" height="26" alt="Python"> &nbsp;
  <img src="https://cdn.simpleicons.org/poetry/60A5FA" height="26" alt="Poetry"> &nbsp;
  <img src="https://cdn.simpleicons.org/docker/2496ED" height="26" alt="Docker Compose"> &nbsp;
  <img src="https://cdn.simpleicons.org/precommit/FAB040" height="26" alt="pre-commit"> &nbsp;
  <img src="https://cdn.simpleicons.org/mermaid/FF3670" height="26" alt="Mermaid"> &nbsp;
  <img src="https://cdn.simpleicons.org/materialformkdocs/526CFE" height="26" alt="Material for MkDocs"> &nbsp;
  <img src="https://cdn.simpleicons.org/claude/D97757" height="26" alt="Claude Code"> &nbsp;
  <img src="https://cdn.simpleicons.org/cursor/000000" height="26" alt="Cursor"> &nbsp;
  <img src="https://cdn.simpleicons.org/githubcopilot/000000" height="26" alt="GitHub Copilot"> &nbsp;
  <img src="https://cdn.simpleicons.org/googlegemini/8E75B2" height="26" alt="Gemini CLI">
</p>

## What this is

Orion Chemicals needs industrial data (sensors, maintenance orders, documents) that people can
trust: read safely from the plant, identified without guesswork, kept with its history, and
reproducible. Its 42 technical requirements are in [docs/requirements](docs/requirements/README.md).

This repository builds that platform **the way we want AI-assisted software to be built**:

- **Specifications first.** Nothing is coded before a written spec, tied to the requirements, has
  been approved.
- **Governed by people.** Two of us, a mentor and a mentee, approve every human gate, at a
  terminal. Agents propose and execute; they cannot approve.
- **AI executes at scale.** Any coding agent (Claude Code, Cursor, Codex, Copilot, Gemini CLI)
  follows the same instructions, skills and checks.
- **Every change teaches.** Each feature ships with a teaching guide that explains every
  decision, from the architecture down to the classes.

> **Status.** The harness is built (dossier 000). Platform features come next, one dossier at a
> time, starting with the catalogue's priorities.

## Start here

Dossier [005](specs/005-signals-signal-faults/spec.md) has an approved design for portable
process generation, optional AVEVA capture and exact replay. Card 01 supplies native contracts;
card 02 adds a licensed Windows capability probe with ten mapped channels and two verified
one-second step/baseline-restoration cycles. Card 03 adds the portable seeded ten-channel
reference process through a Python factory, with bounded streaming and native continuation.
Card 04 adds private canonical capture and exact replay through Python factories, with
integrity checks and honest available history. Card 05 adds physical capture, with two actual
one-hour licensed runs passing the frozen repeatability protocol. Detailed acceptance results
are tracked separately in the dossier validation log.
Card 06 exposes `tssource source probe|capture|replay` with explicit backend outcomes and
safe JSON summaries. Start with the [source command workflow](src/tssource/README.md#source-command-workflow) or the
[AVEVA setup and live proof](src/tssource/README.md#optional-aveva-capability-proof).

| If you are… | Start with | Then |
|---|---|---|
| 🎓 **Learning** (the mentee, or anyone curious) | the [learning path](docs/learn/README.md) | [how the harness works](harness/how-it-works.md), then the [teaching guides](specs/README.md) |
| 🧭 **Following the project** | [where we are](#where-we-are) below | the [requirements](docs/requirements/README.md) and their [traceability](docs/requirements/traceability.md) |
| 🛠️ **Developing** | the [quick start](#quick-start) | [CONTRIBUTING](CONTRIBUTING.md) and the tutorial [your first feature](docs/tutorials/first-feature.md) |
| 🤖 **A coding agent** | [AGENTS.md](AGENTS.md) | the skill of the current phase in `.agents/skills/` |

Everything is also a browsable site with search: `poetry run mkdocs serve` or
`docker compose up docs`, then http://127.0.0.1:8000 ([tutorial](docs/tutorials/docs-site.md)).

## How work happens

Every piece of work is a **dossier** (`specs/<id>-<slug>/`) that moves through seven phases.
Agents draft **one artifact at a time**; we review it with them in the chat (they brief us and
ask specific questions, so approving is never just signing); then each of us approves at a
terminal; machines check what machines can.

```mermaid
flowchart LR
    R[("Requirements<br/>RT01-RT42")] --> G0{"G0<br/>context"}
    G0 --> D["1 Discover<br/>PRD"] --> G1{"◆ G1"}
    G1 --> P["2 Plan<br/>backlog"] --> G2{"◆ G2"}
    G2 --> S["3 Structure<br/>approach"] --> G3{"◆ G3"}
    G3 --> SP["4 Specify<br/>spec · plan · tasks"] --> G4{"◆ G4"}
    G4 --> B["5 Build<br/>code + tests + docs"] --> G5{"G5<br/>checks"}
    G5 --> V["6 Validate<br/>review + teaching guide"] --> G6{"◆ G6"}
    G6 --> L["7 Release & Learn<br/>results"] --> G7{"◆ G7"}
```

◆ = approved by both of us at a terminal · G0 and G5 are closed by machines · an approval is
bound to the exact text approved, so editing it later re-opens the gate.

| Who | Does |
|---|---|
| 👥 **We** (mentor + mentee) | share the need, review every artifact, approve six gates, decide the merge, judge the results |
| 🤖 **Agents** (any tool) | read the requirements and the harness, draft PRD, backlog, approach and spec, build with tests, review each other, write the teaching guide |
| ⚙️ **The machine** | `sdd` computes gate states and records approvals; pre-commit refuses code before an approved spec and runs lint, types, architecture rules, tests and documentation checks |

The full picture, with every rule and how it is enforced: **[how the harness works](harness/how-it-works.md)**.

## Where we are

<!-- sdd:status:start -->
| Spec | Kind | Where it is | G0 | G1 | G2 | G3 | G4 | G5 | G6 | G7 | Guide |
|---|---|---|---|---|---|---|---|---|---|---|---|
| [000 · The SDD harness](specs/000-sdd-harness/prd.md) | enabler | Build (G5) | ✅ | ✅ | ✅ | ✅ | ✅ | 🟠 | ⏸️ | ⏸️ | [📘](specs/000-sdd-harness/teaching-guide.md) |
| [001 · Time-series source: global time core](specs/001-timeseries-source/prd.md) | feature | Build (G5) | ✅ | ✅ | ✅ | ✅ | ✅ | 🟠 | ⏸️ | ⏸️ | [📘](specs/001-timeseries-source/teaching-guide.md) |
| [002 · Harness: item-by-item flow and CI](specs/002-harness-item-flow/prd.md) | feature | Build (G5) | ✅ | ✅ | ✅ | ✅ | ✅ | 🟠 | ⏸️ | ⏸️ | [📘](specs/002-harness-item-flow/teaching-guide.md) |
| [003 · Generator skeleton and throughput spike](specs/003-tssource-skeleton-spike/prd.md) | feature | Build (G5) | ✅ | ✅ | ✅ | ✅ | ✅ | 🟠 | ⏸️ | ⏸️ | [📘](specs/003-tssource-skeleton-spike/teaching-guide.md) |
| [004 · Plant and tag catalogue](specs/004-plant-tag-catalogue/prd.md) | feature | Specify (G4) | ✅ | ✅ | ✅ | ✅ | 🟠 | ⏸️ | ⏸️ | ⏸️ | [📘](specs/004-plant-tag-catalogue/teaching-guide.md) |
| [005 · Portable process time series with optional AVEVA](specs/005-signals-signal-faults/prd.md) | feature | Build (G5) | ✅ | ✅ | ✅ | ✅ | ✅ | ⚪ | ⏸️ | ⏸️ | [📘](specs/005-signals-signal-faults/teaching-guide.md) |

✅ passed · 🟡 partly approved · ⚪ pending · 🟠 stale (changed after approval) · ❌ failed · ⏸️ blocked by an earlier gate
<!-- sdd:status:end -->

<!-- sdd:coverage:start -->
Requirements RT01-RT42: in discovery **1** · specified **8** · delivered **0** · validated **0** · not started **33**. [Full traceability matrix](docs/requirements/traceability.md).
<!-- sdd:coverage:end -->

## Quick start

You need Git, Python 3.11+, [Poetry](https://python-poetry.org/) 2.x and, optionally, Docker.

```bash
poetry install --with docs        # tools and docs into .venv/
poetry run pre-commit install     # the local gates run on every commit
poetry run sdd status             # where every dossier is
```

The synthetic source's civil-time diagnostic uses declared site rules and reports both UTC
candidates for repeated hours. Its timestamp codec rejects malformed ISO offsets before
converting to UTC. For commands and timestamp formats, see the
[time-series source quick start](src/tssource/README.md).

`poetry run tssource plant build --seed 42 --out data/ts_source` produces a private
five-site inventory for repeatable fixture and sampling tests. See the
[plant file contract](src/tssource/README.md#private-plant-fixture) for the output and access rules.
`poetry run tssource catalog build --seed 42 --out data/ts_source` exports the current tag
catalogue and its matching evaluator reference. Share `catalog/tags.parquet` and keep
`truth/tag_key.parquet` with the private inventory.
[Tag catalogue contract, error messages, and recovery](src/tssource/README.md#tag-catalogue-generation)
For persistent Docker output, provision the bind mount for the service user.
[Bind mount setup](src/tssource/README.md#persistent-docker-output)

Before approving anything, put your names in [harness/team.yaml](harness/team.yaml).

**Start a feature by talking to your agent**, in plain words. You don't need to know the RTs:

> *"We want a CRUD to manage the list of industrial data sources."*

The agent reads all 42 requirements, tells you which ones the work serves (or that it is
outside the catalogue, which is allowed with a reason), and once you agree creates the dossier
and its branch. Then it guides you phase by phase; each phase's file is created when the gate
before it passes. Walk-through:
[your first feature](docs/tutorials/first-feature.md).

## What's inside

```mermaid
flowchart LR
    subgraph guides["Guides: what agents read"]
        AG["AGENTS.md<br/>+ pointers for each tool"]
        HN["harness/<br/>constitution · lifecycle · gates · standards"]
        SK[".agents/skills/<br/>one skill per phase"]
    end
    subgraph work["The work"]
        RQ[("docs/requirements/<br/>RT catalogue")]
        SP[("specs/<br/>dossiers")]
        AR[("docs/architecture/<br/>pages · ADRs · logos")]
    end
    subgraph machine["The machine"]
        SDD["<img src='https://cdn.simpleicons.org/python/3776AB' width='28' height='28'/><br/>tools/sdd<br/>gates · approvals · checks"]
        PC["<img src='https://cdn.simpleicons.org/precommit/FAB040' width='28' height='28'/><br/>pre-commit"]
        DC["<img src='https://cdn.simpleicons.org/docker/2496ED' width='28' height='28'/><br/>compose.yaml<br/>docs site"]
    end
    guides --> work
    machine --> work
```

| Folder | Holds |
|---|---|
| [AGENTS.md](AGENTS.md) | the instructions every coding agent follows |
| [harness/](harness/README.md) | the rules: constitution, lifecycle, gates, principles, security, quality, documentation standard, roles, templates |
| [specs/](specs/README.md) | one dossier per piece of work, from PRD to release, with its teaching guide |
| [docs/requirements/](docs/requirements/README.md) | the Orion Chemicals requirements (PDF + YAML catalogue) and their traceability |
| [docs/architecture/](docs/architecture/README.md) | architecture, deployment, decisions (ADRs), logo registry |
| [docs/learn/](docs/learn/README.md) · [docs/tutorials/](docs/tutorials/first-feature.md) | the learning path, primers, glossary, tutorials |
| [docs/research/](docs/research/sdd-landscape.md) | the research behind the harness |
| `tools/` | the `sdd` command and the agent guard (Python, clean architecture) |
| `.agents/skills/` | the canonical skills (Agent Skills standard); `.claude/`, `.cursor/`, `.github/` hold generated adapters |

## Decisions that shape everything

Spec-driven development with our own harness ([ADR-0001](docs/architecture/decisions/0001-spec-driven-development-with-our-own-harness.md)) ·
tool-agnostic sources ([ADR-0002](docs/architecture/decisions/0002-agents-md-and-agent-skills-are-canonical.md)) ·
approvals by people bound to content ([ADR-0003](docs/architecture/decisions/0003-gates-approved-by-people-bound-to-digests.md)) ·
local enforcement, then CI that blocks the merge ([ADR-0024](docs/architecture/decisions/0024-ci-with-github-actions-blocks-merge.md), supersedes [ADR-0004](docs/architecture/decisions/0004-local-enforcement-without-ci.md)) ·
Poetry ([ADR-0005](docs/architecture/decisions/0005-poetry-for-every-python-environment.md)) ·
Docker Compose ([ADR-0006](docs/architecture/decisions/0006-docker-compose-as-the-runtime.md)) ·
clean architecture ([ADR-0007](docs/architecture/decisions/0007-clean-architecture-for-all-python-code.md)) ·
all [decisions](docs/architecture/decisions/README.md).
