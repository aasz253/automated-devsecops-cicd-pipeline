# 10 — Deployment & Rollback (local staging)

## Where deployment actually happens

| Stage | Machine | What happens |
|---|---|---|
| CI publish | GitHub runner | gated image pushed to GHCR by SHA |
| Smoke test | GitHub runner (`deploy.yml`) | pull image, Compose up, poll `/health`, tear down |
| **Staging** | **developer laptop** | `scripts/deploy-local.sh`: pull GHCR image, Compose up, health poll |

The runner cannot deploy to your laptop (separate machines, runner dies
after the job) — any design claiming otherwise is broken until a
self-hosted runner is introduced (advanced; never for fork PRs).

## Prerequisites

Docker installed and daemon running (doc 03), `.env` created from
`.env.example` with a real `APP_SECRET_KEY` for staging, and a
**gate-passed** image tag (commit SHA) from CI.

## Deploy

```bash
IMAGE_TAG=<commit-sha> make staging-up
# = APP_IMAGE=ghcr.io/<owner>/<repo> scripts/deploy-local.sh
#    docker compose pull → up -d → poll http://127.0.0.1:8000/health (≤60s)
```

Expected output ends with `HEALTH OK`. The app then serves `/`, `/health`,
`/auth/register`, `/auth/login`, `/me`. Try it:

```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/auth/register -H 'Content-Type: application/json' \
  -d '{"email":"demo@example.com","password":"correct-horse-battery"}'
```

## Health checks (three layers)

1. **Docker HEALTHCHECK** (Dockerfile + Compose): urllib probe of `/health`
   every 30s; `docker ps` shows `(healthy)`/`(unhealthy)`.
2. **Deploy script poll:** curls `/health` up to ~60s after start; failure
   prints logs and exits 1 with rollback instructions.
3. **`/health` itself** pings SQLite (`SELECT 1`) and returns 503 when the
   DB is unavailable — liveness *and* a readiness signal in one endpoint.

## Rollback

Images are immutable and referenced by SHA, so rollback = redeploy the
previous SHA (no rebuild, no code surgery):

```bash
make rollback PREV_TAG=<previous-commit-sha>
make staging-down        # stop staging entirely (named volume retained)
docker compose -f docker/docker-compose.yml down -v   # also delete data volume (destructive)
```

Record which SHA is deployed where: `reports/security-report.md` +
the workflow run that published the tag are the audit trail (doc 02).

## CI vs CD vocabulary

- **Continuous Integration:** every push builds/tests/scans automatically.
- **Continuous Delivery:** a passed gate produces a *releasable* artifact
  (here: GHCR image) — a human/script chooses to deploy it.
- **Continuous Deployment:** passing the gate *automatically* deploys to
  production with no human step. This project deliberately stops at
  delivery + manual staging promotion; enabling true CD would add
  environment approvals, automated rollback triggers, and monitoring —
  listed as future work in doc 13, not faked here.

## Troubleshooting

| Symptom | Check |
|---|---|
| `docker: command not found` | install per doc 03; new shell/login after group change |
| Pull denied / not found | wrong `IMAGE_TAG`/owner in `APP_IMAGE`; image only publishes from main after gate ALLOW |
| Container exits immediately | `make staging-logs`; often `APP_SECRET_KEY` missing/invalid for `APP_ENV=staging` |
| `/health` never OK | port busy (`ss -ltnp \| grep 8000`), DB volume permission, app crash in logs |
| Rollback unhealthy | previous tag was never published (check GHCR), or `.env` drift since then |
