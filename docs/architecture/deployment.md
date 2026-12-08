# Deployment

The platform runs on one machine with **Docker Compose** (ADR-0006). This page shows what runs, how
it is reached and how it is hardened. It changes in the same branch as `compose.yaml` or any
Dockerfile ([architecture-upkeep.md](../../harness/architecture-upkeep.md)).

## What runs today

```mermaid
flowchart LR
    subgraph host["Host machine (Windows, macOS or Linux)"]
        BR["Browser<br/>http://127.0.0.1:8000"]
        REPO[("Repository working tree<br/>README · docs · harness · specs · tools")]
        subgraph compose["<img src='https://cdn.simpleicons.org/docker/2496ED' width='24' height='24'/> Docker Compose project orion"]
            DOCS["<img src='https://cdn.simpleicons.org/materialformkdocs/526CFE' width='28' height='28'/><br/>service docs<br/>MkDocs + Material · mkdocs serve<br/>user 10001 · read-only rootfs · no capabilities"]
            TSS["<img src='https://cdn.simpleicons.org/python/3776AB' width='28' height='28'/><br/>service tssource<br/>idles healthy · runs bench · no port · one bind data/ts_source"]
        end
        IMG["<img src='https://cdn.simpleicons.org/docker/2496ED' width='28' height='28'/><br/>image orion/docs:local<br/>docker/docs.Dockerfile, 2 stages<br/>Poetry group docs only"]
    end
    BR -->|"loopback only, port 8000"| DOCS
    REPO -->|"bind mounts, read-only"| DOCS
    OUT[("data/ts_source<br/>generated files, git-ignored")] <-->|"one writable bind"| TSS
    IMG -.->|built by docker compose up --build| DOCS
```

| Service | Image | Port | Volumes | Hardening |
|---|---|---|---|---|
| `docs` | `orion/docs:local` from [docker/docs.Dockerfile](../../docker/docs.Dockerfile) (python:3.12-slim, two stages) | `127.0.0.1:8000` | the published folders of the repository, each read-only | non-root user `10001`, `read_only: true` + `/tmp` tmpfs, `cap_drop: [ALL]`, `no-new-privileges`, healthcheck |
| `tssource` | `orion/tssource:local` from [docker/tssource.Dockerfile](../../docker/tssource.Dockerfile) (python:3.12-slim pinned by digest, two stages, groups `main` and `tssource`) | none | one writable bind, `./data/ts_source` | non-root user `10001`, `read_only: true` + `/tmp` tmpfs, `cap_drop: [ALL]`, `no-new-privileges`, healthcheck `tssource health` |

Provision the output bind for the host identity mapped to container UID 10001. The service
health check verifies CLI availability. Before generating files, check that the service can
write to the bind mount. [Provisioning and verification](../../src/tssource/README.md#persistent-docker-output)

```bash
docker compose up --build docs     # start (first build takes a minute)
docker compose ps                  # health
docker compose logs -f docs        # live log
docker compose down                # stop and remove the container
```

The tutorial [the documentation site](../tutorials/docs-site.md) explains the site in depth,
including running it without Docker.

## Rules for every future service

The approved [005 design](../../specs/005-signals-signal-faults/spec.md) treats licensed
AVEVA simulation as external Windows experiment authoring. Card 02's optional host probe uses
Poetry group `aveva`, a trusted local SDK root and the normal licensed desktop session.
It creates no platform service and exposes no port. Prepared artifacts and SDK assets stay
outside images; current live setup is documented in the
[component README](../../src/tssource/README.md#optional-aveva-capability-proof).
Cards 03/04's synthetic and capture/replay Python factories use the existing portable Poetry
environment without vendor assets; they add no service or port. Capture runs use fresh
private output directories, with all answer-bearing files under `truth/process-capture/`.
Card 06 exposes synthetic capture and replay through the existing CLI and Compose service.
Do not infer that AVEVA runs inside the Linux container or is available on other machines.
Card 05's explicit host capture operation uses the same licensed boundary. It creates two
fresh owned one-hour runs and exports each through the portable capture format. Native model
copies/frames and numerical comparison reports remain under the host output's private truth
directory. Neither this operation nor its live tests add a Compose service or proprietary asset.
The owned-model runtime boundary is recorded in [ADR-0038](decisions/0038-isolate-the-local-aveva-sdk-and-runtime.md).

Card 06 exposes `tssource source capture` and `source replay` in the existing Compose service.
The writable `/data/ts_source` bind holds fresh private captures. Replay reads verified archives
without vendor dependencies. `source probe` and `source capture --backend aveva` run on the
licensed Windows host; physical capture receives the installed APS root through the explicit
`--installation` argument. No additional service, port or proprietary image asset is required.

A dossier that adds a service to `compose.yaml` follows the baseline of
[security.md](../../harness/security.md) and documents it here, in the same change:

- an official base image pinned to a version, built in stages so build tools never ship;
- a non-root user, `read_only` root filesystem where possible, `cap_drop: [ALL]`,
  `no-new-privileges`;
- ports bound to `127.0.0.1`; internal traffic on named networks, one per trust zone;
- secrets as Compose `secrets:` from files in `deploy/secrets/` (git-ignored), never as plain
  environment variables in `compose.yaml`;
- named volumes for state, with the backup and restore procedure (RT41) in the service's README;
- a `healthcheck`, and `depends_on: condition: service_healthy` for its dependencies;
- a Compose `profile` when the service is optional, so `docker compose up` stays light.

## Continuous integration is not deployment

GitHub Actions only runs the quality checks of [ADR-0024](decisions/0024-ci-with-github-actions-blocks-merge.md)
on a hosted runner: it never deploys, receives no secret and sees no generated data. The runtime
stays Docker Compose on our machines.
