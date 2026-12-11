# 11 — Testing & Demonstration (Phase 4)

Rule for every scenario: intentionally-broken artefacts live on throwaway
branches or in `/tmp` — **never** in the production build path of `main`.
"Actual result" below records what was really observed during
implementation (Dec 2026, this laptop) vs. what awaits your SonarCloud /
Docker checkpoints. Screenshots to capture are listed per test: prefer the
CI run page + `reports/` artifacts over cropped log images.

## TEST 1 — Clean code ✅ (locally verified; CI pending your Sonar setup)

| | |
|---|---|
| Change | none — `main` as-is |
| Why | baseline: every check must pass on good code, or the pipeline cries wolf |
| Commands | `make test` · `make coverage` · `make scan-fs` · `gitleaks detect …` (needs git repo) |
| Expected | tests green, coverage XML produced, 0 vulns, 0 leaks |
| **Actual** | **Local: 24/24 pytest passed, ~96% coverage; Trivy fs 0/0; uvicorn served `/`, `/health`, register. CI run [48714551453](https://github.com/aasz253/automated-devsecops-cicd-pipeline/actions/runs/48714551453): test ✅, secret-scan ✅, container-scan ✅, sonar skipped (unconfigured), gate ❌ BLOCK (fail-closed on Sonar), publish skipped — exactly the designed behaviour before the Sonar checkpoint** |
| Evidence | terminal output; CI `test` + artifacts `test-report`, `scanned-image` |
| Lesson | a gate that fails clean code gets bypassed — tune rules, not thresholds |
| Fix if failing | read the specific failure; never widen allowlists blindly |

## TEST 2 — Code-quality failure (Sonar) ⏳ pending SonarCloud checkpoint

| | |
|---|---|
| Change | on a branch: add `eval(user_input)`-style code (taint/vulnerability rule) |
| Why | prove SAST + Quality Gate stop a merge/publish |
| Commands | push branch → PR to `main` → watch `sonar` job |
| Expected | Quality Gate **FAILED** (new vulnerability), gate BLOCKs |
| Actual | **Not yet executable**: needs your free SonarCloud org + `SONAR_TOKEN` (doc 05). Gate logic for this path is unit-tested (`sonar_result != success` → BLOCK) |
| Evidence to capture | SonarCloud Quality Gate page + CI sonar/gate jobs |
| Lesson | scanners report; the **gate** (server-side QG + our policy) decides |
| Fix | remove the vulnerable pattern, push, gate re-evaluates |

## TEST 3 — Secret leakage ✅ (locally verified)

| | |
|---|---|
| Change | `make simulate-secret` — throwaway `/tmp` repo, runtime-generated fake AWS pair, committed once |
| Why | prove history scanning + redaction + gate block |
| Expected | Gitleaks exit 1, value redacted, real repo untouched |
| **Actual** | **exit 1 → "security gate would BLOCK"; throwaway repo deleted.** Journey: 24-char key ✗ (format), hex-only ✗ (entropy), AWS `EXAMPLEKEY` ✗ (allowlisted example), random 40-char ✅ detected |
| Evidence | script output (redacted); CI `secret-scan` job on a demo branch |
| Lesson | deleting a secret later doesn't help — **rotate** (doc 06) |
| Fix | rotate credential, purge history, add pre-commit scanning |

## TEST 4 — Vulnerable dependency ✅ (locally verified)

| | |
|---|---|
| Change | `make simulate-vuln` — `/tmp` requirements: `pyyaml==3.13`, `urllib3==1.24.3` |
| Why | prove known-CVE detection maps to gate policy |
| Expected | CRITICAL findings → BLOCK (`fail_on_critical: true`) |
| **Actual** | **12 findings: 2 CRITICAL (`CVE-2017-18342`, pyyaml 3.13), 6 HIGH (incl. `CVE-2023-43804`), 4 MEDIUM** |
| Evidence | Trivy JSON counts; CI container-scan job |
| Lesson | HIGH-only sets *report* under current policy — know your thresholds (doc 09) |
| Fix | bump pins (`pip install -U` + lock review / Dependabot PR), rescan |

## TEST 5 — Vulnerable container base image ⏳ pending Docker/CI run

| | |
|---|---|
| Change | branch: change both `FROM python:3.12-slim` lines to an old tag, e.g. `python:3.8-slim` |
| Why | prove base-layer CVEs surface in the *image* scan even if app deps are clean |
| Commands | push branch → CI `container-scan` (runner has Docker) or locally `docker build` + `trivy image` |
| Expected | Trivy image report with OS-package CVEs; CRITICALs BLOCK |
| **Actual** | **Image scan verified in CI run 48714551453: image built on the runner with the current `python:3.12-slim` base → CRITICAL=0, HIGH=9, MEDIUM=38, LOW=23 (gate PASS on Trivy). The old-base branch variant remains a manual demo: push it and compare counts** |
| Lesson | slim/old bases inherit years of CVEs; rebuilds on patched bases are the fix |
| Fix | restore current base (pin by digest for reproducibility), rebuild, rescan |

## TEST 6 — Failed automated test ✅ (locally verified)

| | |
|---|---|
| Change | throwaway copy + `assert False` test (real repo untouched) |
| Why | prove exit-code propagation stops the line before any publish |
| **Actual** | **pytest exit 1** (`FAILED test_deliberate_failure`), exactly as CI treats it |
| Evidence | local run; CI `test` job red + gate `tests: fail` |
| Lesson | the pipeline's integrity rests on honest exit codes — no `continue-on-error` |
| Fix | fix code or test; re-run `make test` |

## TEST 7 — Successful deployment ⏳ pending Docker install + Sonar setup

| | |
|---|---|
| Change | restore clean `main`; merge/push |
| Expected | all jobs green → gate ALLOW → GHCR image by SHA → `make staging-up` → `/health` OK; rollback to previous SHA works |
| Actual (partial) | Docker image **builds in CI** ✅ (run 48714551453); app verified under uvicorn locally; **GHCR publish correctly skipped** until the gate passes (needs your SonarCloud setup, doc 05), and local staging awaits your Docker install (doc 03) |
| Evidence to capture | CI run (all jobs green), GHCR package page digest, `curl /health`, rollback repeat |
| Lesson | "deployed" = healthy *published artifact*, not a green checkmark alone |

## Screenshot/evidence checklist for your portfolio

CI run overview (all jobs) · gate job log (`SECURITY GATE: ALLOW/BLOCK`) ·
SonarCloud Quality Gate · Gitleaks redacted finding · Trivy JSON summary ·
GHCR package · `curl /health` from staging · one deliberate-failure run.

## Final validation checklist (Phase 9) — evidence, not claims

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | App starts | ✅ | uvicorn locally: `/`, `/health`, register responded |
| 2 | All required tests execute | ✅ | 24 passed locally + CI `test` job |
| 3 | SonarQube analysis works | ⏳ | Needs your SonarCloud org/token (doc 05); job wired + fail-closed until then |
| 4 | Gitleaks detects controlled fake secret | ✅ | `make simulate-secret` exit 1 (redacted, throwaway) |
| 5 | Trivy detects vulnerable dep | ✅ | `make simulate-vuln`: 2 CRITICAL / 6 HIGH / 4 MEDIUM |
| 6 | Gate blocks failed/unconfigured build | ✅ | CI run 48714551453: gate BLOCK, publish skipped; gate unit tests |
| 7 | Clean build passes | ✅ locally / CI-except-Sonar | gate ALLOW locally with all-success inputs; CI green except Sonar-gated BLOCK (by design) |
| 8 | Docker image generation | ✅ CI | `container-scan` built image on runner (no local Docker yet) |
| 9 | GHCR publishing | ⏳ | wired main-only post-gate; runs after Sonar checkpoint |
| 10 | Staging deployment | ⏳ | scripts ready + Compose validated (`docker-compose config`); needs local Docker install |
| 11 | Health checks | ✅ logic / ⏳ in-container | `/health` DB ping verified via uvicorn; Compose healthcheck configured |
| 12 | Rollback instructions valid | ✅ config-level | `rollback-local.sh` by SHA; exercised after first publish |
| 13 | Documentation matches implementation | ✅ | docs written from the implemented files; numbers updated from real runs |
| 14 | No real secrets committed | ✅ | Gitleaks full-history clean on repo (exit 0); `.env` ignored |
| 15 | No mandatory job bypassable | ✅ | no `continue-on-error` on checks; gate fails closed; publish `needs` gate |
