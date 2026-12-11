# 13 — Interview Preparation

Answer out loud, in this order: **what → why → how it can fail → trade-off**.
Short answers below are skeletons — expand with the referenced docs.

## Architecture & CI/CD

**Q: Walk me through your pipeline.**
Push/PR → pytest+coverage → (parallel) Gitleaks full-history, SonarCloud
Quality Gate, build+Trivy+SBOM → central gate script (policy YAML) →
main-only publish of the *scanned* image tar to GHCR by SHA → local Compose
staging + `/health`. PRs/forks never publish. (doc 02)

**Q: Why a separate gate job instead of letting each scanner fail the build?**
Separation of duties + one auditable policy point. Scanners exit-code on
*their* findings; the gate re-evaluates all evidence (incl. re-counting
Trivy severities from JSON) against reviewed thresholds, fails closed on
missing evidence, and emits the decision artifact. (doc 09)

**Q: GitHub-hosted vs self-hosted runners?**
Hosted = isolated, ephemeral, free for public repos, but *cannot reach your
laptop/local services* — so Sonar is cloud and staging deploy is local.
Self-hosted can deploy/see local services but executes workflow code on
*your* machine: never for fork PRs, needs hardening. (docs 02/04)

**Q: CI vs CD vs Continuous Deployment?** Integration = automated
build/test/scan per change. Delivery = artifact releasable (GHCR). Deployment
(CD) = auto-deploy to prod. We stop at delivery + manual staging promotion
on purpose; true CD needs approvals, auto-rollback, monitoring. (doc 10)

## Security controls

**Q: What does SAST miss?** Business-logic flaws, many authz bugs, runtime
and config issues; pattern-based false positives/negatives. Hence layered
controls — and why I never claim "Sonar found everything". (doc 05)

**Q: A secret was committed yesterday and deleted today. Safe?**
No. It's in history/clones forever assuming bots harvest in minutes.
Rotate first, then purge (`git filter-repo`), force-push, re-clone, audit
provider logs. Detection ≠ remediation. (doc 06)

**Q: Explain a CVE/CVSS and your Trivy policy.**
CVE = public flaw ID; CVSS 0–10 severity (we block CRITICAL, report HIGH
under current policy, rescan weekly because new CVEs land daily, bases
pinned/rebuilt). Unfixed findings reported separately. (doc 07)

**Q: How do you stop a fork PR from stealing secrets or publishing?**
Event guards (`if:` on publish), no secrets to forks, read-only token,
least-privilege job permissions (`packages: write` only on publish),
`workflow_run` deploy re-validates branch/event/conclusion. (doc 04)

**Q: Why hash passwords with PBKDF2 stdlib here instead of bcrypt?**
Teaching context: no native wheel fragility, still salted/slow/one-way
(600k iterations, per-hash salt, constant-time compare). Production would
use argon2id via a maintained library, plus MFA/rate-limiting/reset —
explicitly out of scope and stated. (app/security.py)

**Q: Tokens stored how?** Client gets random token once; DB stores only
SHA-256(token) with expiry — a DB leak doesn't leak usable sessions.

## Trade-offs & limitations (say these unprompted)

- SonarCloud Free limits (private LOC, preset gates, main-branch focus) vs
  Community self-hosted (RAM cost, unreachable from hosted runners) — chose
  cloud for CI, local Community kept as optional profile.
- Demo auth lacks MFA, reset, lockout, rate limiting; SQLite is single-node.
- Publish reuses the scanned tar (good) but lacks SLSA provenance signing
  and digest-pinned promotion — next steps.
- `fail_on_high: false` is a *starting* risk posture; a bank would block HIGH.
- No DAST/runtime scanning, no cloud deploy target, no alerting on findings.

## Future improvements (roadmap answer)

Digest-pinned bases + BuildKit provenance/SBOM attestations → cosign
signatures; CodeQL as extra SAST; pre-commit Gitleaks hook; environment
approvals + protected `staging`/`production`; canary/rollback automation;
centralised findings dashboard (Security tab/SARIF upload).

## Real-world mapping

"Where have you seen this?" — PCI DSS/MAS-regulated delivery: evidence per
commit (gate JSON), segregation of publish rights, immutable promoted
artifacts, auditor-ready SBOM. Tools change (Jenkins/GitLab/hosted
scanners); control points don't.
