# 09 — Security Gates & Policy

## What a gate is

A gate is a **decision point with authority to stop the line**. Scanners
produce evidence; the gate applies policy to that evidence and allows or
blocks the next stage (here: image publication, then deployment). Without a
gate, a red scan result is just a suggestion humans override under pressure.

## This repo's policy (`security/security-policy.yaml`)

```yaml
tests:    { required: true }
gitleaks: { required: true, scan_git_history: true }
sonar:    { required: true }          # Quality Gate must pass
trivy:
  fail_on_critical: true              # BLOCK on CRITICAL
  fail_on_high: false                 # HIGH reported; flip to block
artifacts:
  publish_image_only_on_main: true
  publish_from_pull_request: false
  require_gate_pass_before_publish: true
deployment:
  require_health_check: true
```

Change thresholds **here, via reviewed PR** — never by editing a workflow
step ad-hoc to make one run green.

## Pass/fail logic (`scripts/security-gate.py`)

For each mandatory check the gate requires the literal result `success`:
pytest job, Gitleaks job, Sonar Quality Gate. It additionally re-parses
`trivy-image.json`, counts severities, and blocks when CRITICAL > 0 (or
HIGH > 0 if `fail_on_high` is flipped). Decisions:

- **Fail closed:** missing report, skipped job, `not-configured` Sonar,
  cancelled runs → **BLOCK**. Absence of evidence is treated as failure.
- **Single exit contract:** `0 = ALLOW`, `1 = BLOCK`, always writing
  `reports/security-gate.json` (counts + reasons, never secret values).
- **Enforced by construction:** `publish` has `needs: security-gate`, so a
  BLOCK physically prevents the push; the gate uses `if: always()` only to
  *report* blocks after upstream failures — it cannot turn them into passes.

Unit tests for this logic live in `tests/unit/test_security_gate.py`
(clean → ALLOW; failing test / CRITICAL / missing Sonar / missing report →
BLOCK). Run locally from CI artifacts:

```bash
python scripts/security-gate.py --test-result success --sonar-result success \
  --gitleaks-result success --trivy-report reports/trivy-image.json
```

## Why not `continue-on-error: true`?

Because it converts a control into decoration. The one sanctioned use here
is the gate's *artifact download* step: if the download fails, the gate
finds no Trivy report and **blocks** — the failure direction is safe.

## Exception management (how to deviate honestly)

1. Write the exception in the PR: finding, risk analysis, compensating
   control, **expiry date**, owner.
2. Prefer scoped suppressions (one CVE ID in `.trivyignore`, one Gitleaks
   fingerprint, a Sonar "won't fix" with comment) over threshold changes.
3. Exceptions expire and are re-evaluated by the weekly `security.yml` rescan.
4. Never except secrets findings or failing required tests — fix or rotate.

## Interview framing

"Separation of duties": the people/jobs that *produce* evidence (scanners)
cannot *approve* themselves; a small, separately-reviewed policy + gate
script makes the decision, and the artifact (gate JSON + scanned image tar)
is the auditable record tying commit → checks → decision → image digest.
