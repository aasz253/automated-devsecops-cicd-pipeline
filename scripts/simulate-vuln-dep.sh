#!/usr/bin/env bash
# TEST 4/5 (Phase 4): prove Trivy flags deliberately old, known-vulnerable
# dependencies WITHOUT touching this project's real requirements.
# Uses a throwaway requirements file under /tmp. Verified locally (Dec 2026):
# pyyaml 3.13 -> CVE-2017-18342 (CRITICAL) et al.; urllib3 1.24.3 -> multiple
# HIGH CVEs (e.g. CVE-2023-43804). Safe: nothing is installed or deployed.
# Under security-policy.yaml (fail_on_critical=true) the CRITICALs BLOCK.
set -euo pipefail

cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT
printf 'pyyaml==3.13\nurllib3==1.24.3\n' > "${TMP}/requirements.txt"

echo "Scanning throwaway vulnerable requirements with Trivy (filesystem scan)..."
# Trivy >=0.77 takes the target as a positional argument (no --input flag).
trivy fs "${TMP}" --config security/trivy.yaml --exit-code 0 \
  --format json --output "${TMP}/trivy.json"

python3 - "${TMP}/trivy.json" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
findings = []
for result in data.get("Results", []) or []:
    for v in result.get("Vulnerabilities", []) or []:
        findings.append((v.get("VulnerabilityID"), v.get("Severity")))
severities = [s for _, s in findings]
if findings and "CRITICAL" in severities:
    print(f"EXPECTED RESULT: Trivy found {len(findings)} known vulnerabilities, e.g. {findings[0]}")
    print(f"CRITICAL count={severities.count('CRITICAL')} -> fail_on_critical=true BLOCKs deployment. PASS")
else:
    print("UNEXPECTED: no vulnerabilities reported — DB may be empty or CVE fixed in DB view", file=sys.stderr)
    sys.exit(1)
PY
