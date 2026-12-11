#!/usr/bin/env python3
"""Generate reports/security-report.md from REAL tool outputs.

Missing inputs are reported as "not available" — this script never invents
scan results. In CI it runs after the scanners and uploads the report as an
artifact; locally it summarizes whatever reports/ currently contains.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path


def load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def main() -> None:
    reports = Path("reports")
    gate = load_json(reports / "security-gate.json")
    trivy = load_json(reports / "trivy-image.json")

    trivy_lines = "not available (run the container scan first)"
    if trivy is not None:
        counts: dict[str, int] = {}
        for result in trivy.get("Results", []) or []:
            for vuln in result.get("Vulnerabilities", []) or []:
                sev = vuln.get("Severity", "UNKNOWN")
                counts[sev] = counts.get(sev, 0) + 1
        trivy_lines = ", ".join(
            f"{k}={counts.get(k, 0)}" for k in ("CRITICAL", "HIGH", "MEDIUM", "LOW")
        ) or "no vulnerabilities found"

    gate_lines = "not available (run scripts/security-gate.py first)"
    if gate is not None:
        gate_lines = "\n".join(
            f"- {c['name']}: **{c['status']}** — {c['detail']}" for c in gate.get("checks", [])
        )

    commit = os.getenv("GITHUB_SHA") or os.getenv("COMMIT_SHA", "unknown (local run)")
    version = os.getenv("APP_VERSION", "1.0.0")
    when = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    report = f"""# Security Report

> Generated automatically by `scripts/generate-report.py` from tool output.
> Missing sections mean the tool did not run — they are never fabricated.

| Field | Value |
|---|---|
| Scan date (UTC) | {when} |
| Commit SHA | `{commit}` |
| Application version | {version} |

## Tests
Pytest + coverage executed in CI job `test` (see workflow logs/artifacts
`coverage-report`). Local equivalent: `make test`.

## SonarQube Quality Gate
See CI job `sonar` and the SonarCloud dashboard. Gate decision is
re-evaluated by `scripts/security-gate.py` below.

## Gitleaks (secret detection)
See CI job `secret-scan` (full git history). Exit non-zero = blocked.

## Trivy summary
{trivy_lines}

## Security gate decision
**{gate.get('decision', 'not available') if gate else 'not available'}**

{gate_lines}

## Deployment
Local staging only, after gate ALLOW: `make staging-up`
(see docs/10-deployment-and-rollback.md).
"""
    out = reports / "security-report.md"
    reports.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
