# 08 — Docker Explained

## Images vs containers

An **image** is an immutable, layered filesystem snapshot plus metadata
(Entrypoint/CMD, env, user). A **container** is a running instance of an
image with a thin writable layer and its own namespaces (pid/net/mount).
You never "fix" a running container for deployment — you rebuild the image.

**Layers:** each `Dockerfile` instruction typically adds a layer; layers are
cached and shared. Our multi-stage build uses a `builder` stage (venv with
deps) and copies only `/opt/venv` + `app/` into the slim runtime stage —
builders/compilers never reach production images.

## Dockerfile decisions in this repo (`docker/Dockerfile`)

| Choice | Why |
|---|---|
| `python:3.12-slim` base (builder + runtime) | Small attack surface; pinned minor version matches CI |
| venv copied between stages | No pip caches/tooling in runtime |
| non-root `app` user (`USER app`) | Compromised app ≠ root in container |
| `HEALTHCHECK` via stdlib urllib | slim images ship no curl/wget |
| no secrets in image/env defaults | config injected at run time (`.env`/Compose) |
| `.dockerignore` excludes `.git/.venv/.env/reports` | smaller context, no accidental secret baking |

## Docker Compose (`docker/docker-compose.yml`)

Compose describes the *staging* runtime (not CI): one `app` service built
from the same Dockerfile or pulled from GHCR by `IMAGE_TAG`, env from the
untracked `../.env`, a named volume for SQLite data, read-only rootfs,
`cap_drop: ALL`, `no-new-privileges`, published port, and a healthcheck
mirroring the Dockerfile's. Commands:

```bash
docker compose -f docker/docker-compose.yml config   # validate/render (no start)
IMAGE_TAG=<sha> make staging-up                      # pull + up + /health poll
make staging-logs                                    # follow logs
make staging-down                                    # stop (volume kept)
```

## Registries & publishing (GHCR)

A **registry** stores/distributes images; GitHub's is GHCR
(`ghcr.io/<owner>/<repo>`). CI authenticates with the per-run
`GITHUB_TOKEN` (`packages: write` only on the publish job) — no long-lived
registry password exists. Tags used here:

- `:<commit-sha>` — immutable identity of exactly what was tested/scanned.
- `:<app-version>` — human release pointer. (`latest` alone is an
  anti-pattern: mutable, ambiguous, un-auditable.)

The publish job loads the **same image tar that Trivy scanned** and pushes
it, closing the "scanned X, shipped Y" gap. Remaining integrity upgrades
(documented in doc 13): push-by-digest promotion and build provenance/SLSA
attestations via BuildKit/build-push `provenance: true` in a push-mode build.

## SBOM & provenance vocabulary

An **SBOM** lists every package in the image (Trivy emits SPDX here).
**Provenance** is a signed statement of *how* the image was built (source
commit, builder). Together they answer auditors' "what's inside, and where
did it come from?" — the image-layer analogue of the gate's commit evidence.
