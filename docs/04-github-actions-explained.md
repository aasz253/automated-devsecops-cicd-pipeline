# 04 — GitHub Actions Explained

## Core vocabulary (as used in this repo)

| Concept | Meaning |
|---|---|
| **Workflow** | A YAML file in `.github/workflows/` describing automation (`ci.yml`, `security.yml`, `deploy.yml`). |
| **Event** | What triggers it: `push`, `pull_request`, `workflow_dispatch` (manual button), `schedule` (cron), `workflow_run` (after another workflow). |
| **Job** | A unit running on one fresh runner VM. Jobs run **in parallel** unless linked with `needs:`. They do not share a filesystem — they exchange **artifacts**. |
| **Step** | A command (`run:`) or action invocation (`uses:`) inside a job, executed sequentially. |
| **Runner** | The ephemeral GitHub-hosted Linux VM (4 vCPU-class) destroyed after the job. Anything installed exists only for that job. |
| **Action** | A reusable step unit (e.g. `actions/checkout@v7`). Pin major versions; Dependabot proposes bumps. |
| **Artifact** | Files uploaded/downloaded between jobs/runs (`actions/upload-artifact@v7`). Used here for coverage XML, Trivy JSON, and the scanned image tar. |
| **Secret** | Encrypted repo/org variable injected into jobs (`secrets.SONAR_TOKEN`). Masked in logs; **never available to fork PRs**. |
| **Variable** | Non-secret config (`vars.SONAR_ORGANIZATION`) — safe to reference in `if:` conditions. |
| **Permissions** | Per-job least-privilege grants on the automatic `GITHUB_TOKEN`. Top level here: `permissions: {}` (nothing), jobs add only what they need. |

## How jobs communicate here

```text
test ──(artifact: reports/coverage.xml)──▶ sonar
test ─┬─▶ container-scan ─(artifact: trivy JSON + image.tar.gz + SBOM)─▶ security-gate
secret-scan ──────────────────────────────────────────────────────────▶ security-gate
security-gate ─(needs: success)─▶ publish (push to main only)
```

Key mechanics to be able to explain in an interview:

- **`needs:`** is both ordering *and* a condition: by default a job runs
  only if all needed jobs succeeded. The gate deliberately uses
  `if: always()` so it can *report* a block after an upstream failure —
  but it then exits 1, and `publish` (which `needs` the gate) still cannot run.
- **Exit codes are the contract.** A `run:` step whose command exits
  non-zero fails the job. Pytest, Gitleaks and the gate script all rely on
  this; there is intentionally **no `continue-on-error`** on any security check.
- **Artifacts cross job boundaries.** Each job starts from a fresh checkout,
  so the coverage XML and Trivy data travel as artifacts, not files.
- **`concurrency:`** cancels superseded PR runs to save minutes.
- **Event trust differences:** `pull_request` from a fork gets a read-only
  token and no secrets; `push` to `main` is where publishing is allowed.
  `deploy.yml` listens via `workflow_run` and re-checks event/branch/
  conclusion before doing anything.

## The three workflows

1. **`ci.yml`** — the gate pipeline (push/PR/dispatch to `main`): test →
   (parallel) secret-scan, sonar, container-scan → security-gate → publish.
2. **`security.yml`** — weekly scheduled rescan + rescans when security
   configs/dependencies change. New CVEs appear daily; yesterday's clean
   image must be re-evaluated.
3. **`deploy.yml`** — after a successful main-branch CI run, pulls the
   published GHCR image and smoke-tests it with Compose **inside the
   runner**. It cannot deploy to the developer laptop (different machine);
   the durable local deployment is `scripts/deploy-local.sh`.

## Permissions in this repo (least privilege)

| Job | Grant | Why |
|---|---|---|
| test / secret-scan / sonar / container-scan / gate | `contents: read` | checkout + artifacts only |
| publish | `+ packages: write` | push to GHCR with the ephemeral token |
| deploy smoke test | `+ packages: read` | pull the published image |

## Secrets & variables used

| Name | Kind | Used by | Setup |
|---|---|---|---|
| `SONAR_TOKEN` | secret | sonar job | you create it in SonarCloud (doc 05) |
| `SONAR_ORGANIZATION` | variable | sonar job `if:` + args | repo Settings → Variables |
| `SONAR_PROJECT_KEY` | variable | sonar job args | repo Settings → Variables |
| `GITHUB_TOKEN` | automatic | GHCR login (publish/pull) | provided by GitHub per run; nothing to configure |

## Troubleshooting Actions

- **Job skipped?** Check its `if:` (sonar needs the variable set; publish
  needs a main-branch push).
- **Artifact not found?** The producing job must upload with the exact
  `name:`; gate jobs use `continue-on-error` on the *download step only*
  and then fail closed on the missing report — a missing artifact can
  never turn into a pass.
- **Minutes exhausted (private repo)?** Public repos: standard runners are
  free. Private Free-plan repos have a monthly compute allowance.
