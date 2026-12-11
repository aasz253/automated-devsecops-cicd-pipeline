"""Unit tests for scripts/security-gate.py decision logic (no real scans)."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("yaml")

GATE_PATH = Path(__file__).resolve().parents[2] / "scripts" / "security-gate.py"
spec = importlib.util.spec_from_file_location("security_gate", GATE_PATH)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

POLICY = {"version": 1, "trivy": {"fail_on_critical": True, "fail_on_high": False}}


def args(**overrides):
    base = dict(
        test_result="success",
        sonar_result="success",
        gitleaks_result="success",
        trivy_report=None,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def write_trivy(tmp_path, severities):
    report = {
        "Results": [
            {
                "Vulnerabilities": [
                    {"VulnerabilityID": f"CVE-FAKE-{i}", "Severity": s}
                    for i, s in enumerate(severities)
                ]
            }
        ]
    }
    path = tmp_path / "trivy.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return str(path)


def test_clean_run_allows(tmp_path):
    verdict = gate.evaluate(args(trivy_report=write_trivy(tmp_path, ["LOW"])), POLICY)
    assert verdict["decision"] == "ALLOW"


def test_failing_test_blocks(tmp_path):
    verdict = gate.evaluate(
        args(test_result="failure", trivy_report=write_trivy(tmp_path, [])), POLICY
    )
    assert verdict["decision"] == "BLOCK"


def test_critical_trivy_blocks(tmp_path):
    verdict = gate.evaluate(
        args(trivy_report=write_trivy(tmp_path, ["CRITICAL"])), POLICY
    )
    assert verdict["decision"] == "BLOCK"


def test_high_allowed_by_default_policy(tmp_path):
    verdict = gate.evaluate(
        args(trivy_report=write_trivy(tmp_path, ["HIGH"])), POLICY
    )
    assert verdict["decision"] == "ALLOW"


def test_missing_sonar_fails_closed(tmp_path):
    verdict = gate.evaluate(
        args(sonar_result="not-configured", trivy_report=write_trivy(tmp_path, [])),
        POLICY,
    )
    assert verdict["decision"] == "BLOCK"


def test_missing_trivy_report_blocks(tmp_path):
    verdict = gate.evaluate(args(trivy_report=str(tmp_path / "nope.json")), POLICY)
    assert verdict["decision"] == "BLOCK"
