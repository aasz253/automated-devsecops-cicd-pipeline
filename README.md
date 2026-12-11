# Automated DevSecOps CI/CD Pipeline with Security Gates

A production-oriented teaching project: a small FastAPI application delivered
through GitHub Actions with **automated tests, SonarQube Quality Gate,
Gitleaks secret scanning, Trivy container scanning, a central fail-closed
security gate, GHCR image publishing, and local Docker Compose staging**.

> Built to be understood and defended in a DevSecOps interview — every
> component is documented in [`docs/`](docs/), including what is *not* yet
> configured (see [Honest status](#honest-status) below).

## Architecture in one picture

```mermaid
flowchart LR
  dev[Developer<br/>git push / PR] --> gh[GitHub triggers]
  gh --> runner[GitHub-hosted runners<br/>ephemeral]
  runner --> test[pytest + coverage]
  runner --> sonar[SonarCloud<br/>Quality Gate]
  runner --> leak[Gitleaks<br/>full-history secret scan]
  runner --> scan[Build image + Trivy + SBOM]
  test & sonar & leak & scan --> gate{Security gate<br/>security-policy.yaml}
  gate -->|PASS, main only| ghcr[(GHCR<br/>image by commit SHA)]
  gate -.->|FAIL| stop[STOP: no image, no deploy]
  ghcr --> laptop[Developer laptop<br/>Docker Compose staging + /health]
```

Full diagrams (CI flow, gate decision, deployment lifecycle, failure &
remediation) are in [docs/02-system-architecture.md](docs/02-system-architecture.md).

## Pipeline jobs

| Job | Tool | Blocks if |
|---|---|---|
| Automated tests | pytest | any required test fails |
| SAST / Quality Gate | SonarCloud | Quality Gate not PASSED (fail-closed when unconfigured) |
| Secret detection | Gitleaks (pinned binary) | any finding in tree + git history |
| Container scan | Trivy | CRITICAL CVE (policy; HIGH reported) |
| **Security gate** | `scripts/security-gate.py` + `security/security-policy.yaml` | any mandatory check fails |
| Publish | Docker → GHCR | not main, or gate failed |
| Staging deploy | Docker Compose (local) | gate failed, or `/health` fails |

Pull requests — especially from forks — **never** publish images or deploy,
and never receive secrets. Workflows run with least-privilege
`permissions: {}` by default.

## Run it locally

```bash
make install     # venv + pinned dependencies (requirements-dev.txt)
make test        # unit + integration tests
make coverage    # -> reports/coverage.xml (consumed by Sonar)
make run         # http://127.0.0.1:8000/  (/health, /auth/register, /auth/login, /me)
make scan-secret # Gitleaks (needs local gitleaks binary, docs/03)
make scan-fs     # Trivy filesystem scan (needs local trivy binary)
make docker-build
IMAGE_TAG=<commit-sha> make staging-up   # after Docker is installed (docs/03)
```

Configuration is environment-only (`.env.example` → `.env`, never committed).
Passwords are hashed with salted PBKDF2-HMAC-SHA256; session tokens are
stored only as SHA-256 hashes.

## Prove the gate works (Phase 4 simulations)

```bash
make simulate-secret   # fake credential in a THROWAWAY repo -> Gitleaks exits 1
make simulate-vuln     # urllib3==1.24.3 in /tmp -> Trivy reports known CVEs
```

Plus branch-based demos in
[docs/11-testing-and-demonstration.md](docs/11-testing-and-demonstration.md)
(clean build, quality failure, vulnerable base image, failing test,
successful deploy) with expected vs actual results and evidence to capture.

## Repository layout

```
app/                  FastAPI app (config, security, database, main)
tests/                unit/ + integration/ (incl. security-gate logic tests)
.github/workflows/    ci.yml · security.yml (weekly rescan) · deploy.yml (smoke test)
security/             security-policy.yaml · trivy.yaml · gitleaks.toml
scripts/              security-gate.py · generate-report.py · deploy/rollback · simulations
docker/               Dockerfile · docker-compose.yml · optional local Sonar compose
docs/                 14 teaching documents (01 overview … 14 glossary)
reports/              generated tool output (git-ignored)
```

## Honest status

Verified locally during implementation: app starts, 24/24 pytest tests pass
(~96% coverage of `app/`), gate-logic unit tests pass, Gitleaks simulation
detects a runtime-generated fake credential (exit 1, redacted, throwaway),
Trivy simulation flags a known-vulnerable dependency.

First CI run on GitHub ([run 48714551453](https://github.com/aasz253/automated-devsecops-cicd-pipeline/actions/runs/48714551453)):
tests ✅ · Gitleaks ✅ · Docker build + Trivy image scan + SBOM ✅
(CRITICAL=0, HIGH=9, MEDIUM=38, LOW=23) · Sonar skipped (unconfigured) ·
gate **BLOCK** (fail-closed) · publish skipped. The weekly
`security.yml` rescan passed. Connecting SonarCloud (below) is the one
remaining step to a fully green main-branch pipeline.

Requires **your** accounts/interaction before the full cloud pipeline is green:

1. **SonarCloud (free)** — create org → set repo variables
   `SONAR_ORGANIZATION`, `SONAR_PROJECT_KEY` and secret `SONAR_TOKEN`
   (steps in docs/05). Until then the CI gate **fails closed by design**.
2. **Docker on this laptop** — needs your sudo password interactively
   (docs/03). Image build/scan is meanwhile verified on GitHub runners.
3. **GHCR publish / staging deploy** — occur only after (1) and a main-branch
   push whose gate passes.

Nothing in this repo contains a real secret. See [SECURITY.md](SECURITY.md).
