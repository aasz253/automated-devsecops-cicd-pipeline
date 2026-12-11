#!/usr/bin/env bash
# TEST 3 (Phase 4): prove Gitleaks blocks a leaked credential.
# Creates a THROWAWAY git repo under /tmp with a FAKE AWS-style key, scans it
# (output redacted), and always cleans up. The fake key is generated at
# runtime and never committed to this project. Never put a real key here.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT

# AKIA + 16 chars is the AWS key-id format; the 40-char secret is random
# high-entropy data generated NOW (AWS's published EXAMPLEKEY is allowlisted
# by scanners, and hex-only keys fall under entropy filters).
FAKE_ID="AKIA$(head -c 2000 /dev/urandom | tr -dc 'A-Z0-9' | cut -c1-16)"
FAKE_SECRET="$(head -c 4000 /dev/urandom | tr -dc 'A-Za-z0-9/+' | cut -c1-40)"
cd "${TMP}"
git init -q
git config user.email "sim@example.com"; git config user.name "simulation"
printf 'aws_access_key_id = "%s"\naws_secret_access_key = "%s"\n' "${FAKE_ID}" "${FAKE_SECRET}" > config.py
git add config.py
git commit -qm "simulated leak (throwaway)"

echo "Scanning throwaway repo (secret values are redacted by gitleaks)..."
set +e
gitleaks detect --source "${TMP}" --config "${REPO_ROOT}/security/gitleaks.toml" --redact >/dev/null 2>&1
# findings are judged by exit code only; --redact avoids printing secret values
EXIT=$?
set -e

if [[ "${EXIT}" -ne 0 ]]; then
  echo "EXPECTED RESULT: gitleaks exit=${EXIT} -> security gate would BLOCK. PASS"
else
  echo "UNEXPECTED: gitleaks did not detect the fake key (exit=0). Investigate rules/config." >&2
  exit 1
fi
