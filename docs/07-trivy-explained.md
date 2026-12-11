# 07 — Trivy Explained (Container & Dependency Vulnerability Scanning)

## Concepts

- **CVE (Common Vulnerabilities and Exposures):** a public ID for a known
  flaw, e.g. `CVE-2017-18342`. **CVSS** scores severity 0–10 (Low 0.1–3.9,
  Medium 4–6.9, High 7–8.9, Critical 9–10) combining exploitability and impact.
  Scanner severities (CRITICAL/HIGH/…) usually derive from CVSS plus vendor
  advisories — treat them as prioritisation, not proof of exploitability.
- **Container image** = stacked read-only **layers** (base OS → packages →
  your code). A vulnerable base layer makes every image built on it
  vulnerable until you rebuild on a patched base — hence digest/tag bumps
  and scheduled rescans (`security.yml`).
- **SBOM** (Software Bill of Materials): a machine-readable inventory of
  everything in the image (SPDX/CycloneDX). CI generates
  `sbom.spdx.json` with Trivy for supply-chain/audit use.

## How Trivy identifies vulnerabilities

Trivy unpacks the image/filesystem, inventories OS packages (apk/dpkg/rpm)
and language deps (pip lockfiles/requirements, npm, …), then matches each
package+version against its vulnerability DB (built from CVE feeds):

```bash
trivy fs . --config security/trivy.yaml --format json --output reports/trivy-fs.json
trivy image devsecops-demo:<sha> --format json --output reports/trivy-image.json
trivy image devsecops-demo:<sha> --format spdx-json --output reports/sbom.spdx.json
```

CI uses `aquasecurity/trivy-action` with the same semantics (image scan by
locally built tag; `severity: CRITICAL,HIGH,MEDIUM,LOW`, `ignore-unfixed`).

## Verified local evidence (this machine, Dec 2026)

| Target | Command | Actual result |
|---|---|---|
| This repo (filesystem) | `make scan-fs` | **0 vulnerabilities, 0 misconfigurations** in `reports/trivy-fs.json` |
| Built image (CI run 48714551453) | `container-scan` job → gate log | Docker build succeeded on the runner; Trivy image: **CRITICAL=0, HIGH=9, MEDIUM=38, LOW=23** (within policy; HIGHs tracked for base-image updates) |
| Throwaway vulnerable deps | `make simulate-vuln` | `pyyaml==3.13` + `urllib3==1.24.3` in `/tmp` → **12 findings (2 CRITICAL: CVE-2017-18342; 6 HIGH incl. CVE-2023-43804; 4 MEDIUM)** → gate policy BLOCKs |

Note the version lesson: Trivy ≥0.77 takes the target **positionally**
(`trivy fs <path>`) — the old `--input` flag errors with a long usage dump.
And `urllib3` alone produced only HIGHs, which our policy *reports* without
blocking — policy semantics matter, not just scanner output.

## Severity policy here (`security/security-policy.yaml` + `trivy.yaml`)

| Severity | Gate behaviour (initial policy) |
|---|---|
| CRITICAL | **BLOCK** (`fail_on_critical: true`) |
| HIGH | Reported in gate output; flip `fail_on_high: true` to block |
| MEDIUM / LOW | Reported |

The scanner step exits 0 and writes JSON; the **gate job** parses counts and
fails the pipeline there — one auditable decision point, reproducible
locally. `ignore-unfixed: true` means findings with no published fix are
listed but don't block (you cannot patch what upstream hasn't) — review
them in the scheduled rescan.

## False positives & remediation

- **Not exploitable here** (vulnerable function unused): document the
  analysis; prefer upgrading anyway when a fix exists. Suppressions
  (`.trivyignore`) need a reason + expiry — see doc 09 exceptions.
- **Fix path:** bump the dependency (`pip` pins + Dependabot PR), or bump the
  base image tag/digest and **rebuild** (layers are immutable — editing a
  running container fixes nothing), then re-scan the *rebuilt* image.
- **Pin bases by digest** in real projects (`python:3.12-slim@sha256:…`) so
  rebuilds are reproducible; tags move.
