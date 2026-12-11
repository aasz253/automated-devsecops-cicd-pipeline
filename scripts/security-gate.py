#!/usr/bin/env python3
"""Central security gate.

Evaluates test / Sonar / Gitleaks / Trivy results against
security/security-policy.yaml and writes reports/security-gate.json.
Exit 0 = deployment allowed, exit 1 = deployment BLOCKED.

Design rules:
- Fail closed: missing/skipped/not-configured mandatory checks block.
- No secret values are ever read or printed; Trivy JSON is parsed for
  severity *counts* only.
- The gate is a separate job/step from the scanners so the decision is
  auditable in one place.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


def load_policy(path: Path) -> dict:
    if yaml is None:
        raise SystemExit("PyYAML required: pip install -r requirements-dev.txt")
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def trivy_counts(report_path: Path | None) -> Counter:
    counts: Counter = Counter()
    if report_path is None or not report_path.exists():
        counts["MISSING_REPORT"] = 1
        return counts
    data = json.loads(report_path.read_text(encoding="utf-8"))
    for result in data.get("Results", []) or []:
        for vuln in result.get("Vulnerabilities", []) or []:
            counts[vuln.get("Severity", "UNKNOWN")] += 1
    return counts


def evaluate(args, policy: dict) -> dict:
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "status": "pass" if ok else "fail", "detail": detail})

    check("tests", args.test_result == "success",
          f"pytest result={args.test_result}")
    check("gitleaks", args.gitleaks_result == "success",
          f"gitleaks result={args.gitleaks_result}")

    if args.sonar_result == "success":
        check("sonar_quality_gate", True, "Sonar Quality Gate passed")
    else:
        # Fail closed: skipped/not-configured Sonar blocks main-branch publish.
        check("sonar_quality_gate", False,
              f"Sonar result={args.sonar_result} (fail-closed; configure SonarCloud, docs/05)")

    counts = trivy_counts(Path(args.trivy_report) if args.trivy_report else None)
    trivy_cfg = policy.get("trivy", {})
    critical = counts.get("CRITICAL", 0)
    high = counts.get("HIGH", 0)
    if "MISSING_REPORT" in counts:
        check("trivy", False, "Trivy report missing — cannot prove image is clean")
    elif trivy_cfg.get("fail_on_critical", True) and critical > 0:
        check("trivy", False, f"{critical} CRITICAL vulnerabilities")
    elif trivy_cfg.get("fail_on_high", False) and high > 0:
        check("trivy", False, f"{high} HIGH vulnerabilities (policy fail_on_high=true)")
    else:
        check("trivy", True,
              f"CRITICAL={critical} HIGH={high} MEDIUM={counts.get('MEDIUM', 0)} "
              f"LOW={counts.get('LOW', 0)} (within policy)")

    blocked = any(c["status"] == "fail" for c in checks)
    return {
        "decision": "BLOCK" if blocked else "ALLOW",
        "checks": checks,
        "trivy_counts": dict(counts),
        "policy_version": policy.get("version", 1),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", default="security/security-policy.yaml")
    parser.add_argument("--test-result", default="not-run")
    parser.add_argument("--sonar-result", default="not-configured")
    parser.add_argument("--gitleaks-result", default="not-run")
    parser.add_argument("--trivy-report", default="reports/trivy-image.json")
    parser.add_argument("--output", default="reports/security-gate.json")
    args = parser.parse_args()

    verdict = evaluate(args, load_policy(Path(args.policy)))
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(verdict, indent=2) + "\n", encoding="utf-8")

    print(f"SECURITY GATE: {verdict['decision']}")
    for c in verdict["checks"]:
        print(f"  [{c['status'].upper()}] {c['name']}: {c['detail']}")
    return 1 if verdict["decision"] == "BLOCK" else 0


if __name__ == "__main__":
    sys.exit(main())
