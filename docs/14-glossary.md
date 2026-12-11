# 14 — Glossary

| Term | Plain definition | Example in this project |
|---|---|---|
| CI / CD | automated integration / delivery (+deployment) of changes | push → tests/scans → GHCR image |
| Runner | ephemeral VM executing one job | GitHub-hosted Ubuntu runner |
| Artifact | file passed between jobs/runs | `coverage.xml`, `trivy-image.json`, image tar |
| Exit code | process result signalling success(0)/failure(non-zero) | pytest/Gitleaks/gate failing the job |
| SAST | static analysis of source code for flaws | SonarQube rules over `app/` |
| Vulnerability | confirmed exploitable flaw pattern | Sonar "vulnerability" issue |
| Security hotspot | suspicious code needing human review | password handling, redirects |
| Quality Gate | server-side pass/fail policy after analysis | SonarCloud gate must be PASSED |
| Secret scanning | searching code/history for credentials | Gitleaks over full git history |
| Entropy | randomness measure used to spot keys vs prose | hex-only fake keys missed; random 40-char caught |
| CVE / CVSS | public flaw ID / 0–10 severity score | CVE-2017-18342 (CRITICAL) in the simulation |
| SCA | scanning third-party dependencies for CVEs | Trivy over `requirements.txt` |
| Container image / layer | immutable stacked filesystem / one stratum of it | `python:3.12-slim` + venv + app layers |
| Registry | store/distribution for images | GHCR (`ghcr.io/<owner>/<repo>:<sha>`) |
| SBOM | inventory of every package in an image | `sbom.spdx.json` from Trivy |
| Provenance | signed record of how an artifact was built | BuildKit attestations (future work here) |
| Fail closed | missing evidence ⇒ deny | unconfigured Sonar ⇒ gate BLOCK |
| Least privilege | grant only the rights each job needs | `packages: write` only on publish |
| Ephemeral token | short-lived per-run credential | `GITHUB_TOKEN` for GHCR |
| Health check | probe that the service is actually serving | `/health` + Docker HEALTHCHECK poll |
| Rollback | redeploying the previous immutable artifact | `make rollback PREV_TAG=<sha>` |
| Digest | content hash identifying an image exactly | `@sha256:…` (pin bases/promote by digest) |
| Tag | mutable human name for an image | `:<commit-sha>` preferred over `:latest` |
