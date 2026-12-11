# 02 — System Architecture

## The one fact everything depends on

A **GitHub-hosted runner** is a short-lived VM that GitHub starts for a job
and destroys afterwards. It is not your laptop. Therefore:

- CI cannot reach a SonarQube on your `localhost` → CI uses **SonarCloud**.
- CI cannot run `docker compose up` on your machine → the durable staging
  deployment is a **local script** (`scripts/deploy-local.sh`) pulling the
  GHCR image; the `deploy.yml` workflow only *smoke-tests* the image inside
  the runner.
- Filesystem state does not persist between jobs → jobs communicate via
  `needs:` results and **artifacts** (coverage XML, Trivy JSON, saved image).

## 1 · Overall system architecture

```mermaid
flowchart TB
  subgraph DEV[Developer laptop - Kali]
    code[app/ tests/ security/]
    staging[Docker Compose staging<br/>app container + volume]
    localtools[local gitleaks / trivy<br/>optional pre-push]
  end
  subgraph GH[GitHub]
    repo[(Repository<br/>git history)]
    subgraph RUNNER[GitHub-hosted runner - ephemeral]
      t[test: pytest+coverage]
      so[sonar: SonarCloud QG]
      gl[gitleaks: tree+history]
      tr[build + trivy + SBOM]
      gate[security gate]
    end
    ghcr[(GHCR image by SHA)]
    sc[SonarCloud<br/>free/OSS]
  end
  code -->|push / PR| repo --> RUNNER
  so <-->|scanner HTTPS| sc
  gate -->|main only, PASS| ghcr
  ghcr -->|docker pull| staging
  localtools -.->|same configs| code
```

## 2 · CI/CD execution flow

```mermaid
flowchart TD
  A[push / PR to main / manual dispatch] --> B[test job]
  B --> C{tests pass?}
  C -->|no| X[workflow red - nothing else deploys]
  C -->|yes| D[secret-scan: gitleaks full history]
  B --> E[sonar: needs test, needs coverage artifact]
  B --> F[container-scan: build image, Trivy, SBOM, save tar]
  D & E & F --> G[security-gate: always-run evaluator]
  G --> H{policy pass?}
  H -->|no| X
  H -->|yes + push to main| I[publish: load scanned tar, push GHCR by SHA]
  H -->|yes + PR| J[stop - PRs never publish]
  I --> K[deploy.yml smoke test in runner]
  I --> L[developer: make staging-up on laptop]
```

Jobs run in parallel where independent (secret-scan, container-scan) and
sequentially where dependent (`needs:`). Sonar needs the test job's coverage
artifact. The gate uses `if: always()` so it still reports *why* a build was
blocked even when an upstream job failed — and fails closed.

## 3 · Security gate decision flow

```mermaid
flowchart TD
  a[test result] --> g{ALL mandatory checks pass?}
  b[sonar result] --> g
  c[gitleaks result] --> g
  d[trivy-image.json counts] --> p[security-policy.yaml thresholds]
  p --> g
  g -->|test=gailure| BLOCK1[BLOCK]
  g -->|sonar skipped/not-configured| BLOCK2[BLOCK - fail closed]
  g -->|gitleaks failure| BLOCK3[BLOCK]
  g -->|CRITICAL greater than 0| BLOCK4[BLOCK]
  g -->|all pass| ALLOW[ALLOW publish]
```

The gate (`scripts/security-gate.py`) re-counts Trivy severities from the
JSON report instead of trusting the scanner's exit code alone, so the
decision is reproducible locally with `make gate` from the same artifacts.

## 4 · Deployment lifecycle

```mermaid
flowchart LR
  ci[CI gate ALLOW] --> pub[GHCR image :sha]
  pub --> pull[scripts/deploy-local.sh<br/>docker compose pull]
  pull --> run[compose up -d]
  run --> hc{GET /health poll}
  hc -->|ok| ok[staging healthy<br/>record tag in reports]
  hc -->|fail x30| rb[rollback-local.sh<br/>previous SHA]
  rb --> hc2{GET /health}
  hc2 -->|ok| ok
```

## 5 · Failure and remediation flow

```mermaid
flowchart TD
  f[check fails] --> read[read job log - values redacted]
  read --> fix[fix on branch: code/deps/config]
  fix --> rerun[re-run CI - same checks, no bypass]
  rerun -->|pass| merge[merge to main]
  rerun -->|fail| read
  leak{secret involved?} -->|yes| rotate[ROTATE credential first<br/>then purge history]
  rotate --> fix
```

## Component relationships & security control points

| Boundary | Control |
|---|---|
| PR/fork → CI | untrusted: no secrets, no publish/deploy jobs; jobs have `contents: read` |
| `main` push → publish | requires gate success (`needs:`), `packages: write` only on publish job |
| Scanner → gate | JSON artifacts; gate counts severities; missing report = BLOCK |
| GHCR → laptop | pull by immutable SHA tag; local `.env` untracked; container non-root, `cap_drop: ALL`, read-only rootfs |
| Sonar scanner → SonarCloud | `SONAR_TOKEN` secret, only used by sonar job; never available to PR jobs without config |
| Image build → publish | the *scanned* image tar is loaded and pushed, so what was scanned is what ships |

## Data flow of secrets

CI secrets exist only as GitHub Actions Secrets, injected as env vars into
single jobs, masked in logs, and never written to artifacts. The sole
registry credential is the per-run `GITHUB_TOKEN` with job-scoped
permissions. Locally, `.env` is git-ignored and Gitleaks will catch an
accidental commit of it.
