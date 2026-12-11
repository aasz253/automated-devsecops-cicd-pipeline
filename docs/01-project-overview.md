# 01 — Project Overview

## Problem being solved

Teams ship code through CI/CD pipelines that often have *no* security
evidence: tests may not run, secrets leak into git history, container images
ship with known critical CVEs, and "deployment" happens because a workflow
file says so — not because a policy was evaluated. In regulated industries
(banking, fintech, health) auditors ask three questions:

1. What checks ran on this exact commit?
2. What were the results?
3. Prove nothing deployed while a mandatory check was failing.

This project builds a small but complete system that can answer all three.

## Objectives

- A **working** GitHub Actions pipeline: test → SAST → secret scan →
  container scan → central security gate → publish → staging deploy.
- Every decision **fail-closed**: missing/failed/skipped mandatory checks
  block publication. No `continue-on-error` bypasses.
- Free/open-source tooling only (GitHub-hosted runners on a public repo,
  SonarCloud free/OSS, Trivy and Gitleaks under permissive licences, GHCR
  with the ephemeral `GITHUB_TOKEN`). No paid account is required.
- Documentation that teaches *why* each component exists, so the design can
  be reproduced and defended without this codebase.

## Scope

**In scope:** a FastAPI demo app (homepage, health check, register/login
demo with validated input and hashed passwords, security headers, SQLite),
pytest unit/integration tests with coverage, SonarCloud Quality Gate,
Gitleaks full-history scanning, Trivy filesystem/image scanning + SBOM,
a policy-driven gate script, GHCR publishing by commit SHA, local staging
via Docker Compose with health checks and rollback, failure simulations,
and 14 teaching documents.

**Out of scope (stated limitations, see doc 13):** production identity
(MFA, password reset, rate limiting), managed cloud deployment, runtime
monitoring, DAST, and any claim that static analysis finds *every*
vulnerability — it does not, which is exactly why multiple independent
checks are layered.

## Expected outcomes

A reviewer can clone the repo, push a change, and watch: tests run with
coverage; a leaked fake credential fails the secret job; a vulnerable
dependency fails the gate; a clean `main` build publishes an immutable
GHCR image tagged by commit SHA; and the same image deploys locally with
`make staging-up` and passes `/health`.

## Real-world applications

The same shape (adapted) is used in banks and fintechs under regulations
like PCI DSS and MAS TRM: separation of duties between verification and
deployment, least-privilege CI tokens, immutable artifacts promoted between
environments, and evidence artifacts retained per release. The tools differ
(Jenkins/GitLab, Snyk, private registries); the *control points* — test,
SAST, secret scan, SCA/container scan, gate, signed provenance — do not.
