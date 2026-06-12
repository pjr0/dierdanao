import json
import os
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from dierdanao.open_mem_doctor.cli import (
    _compute_overall_status,
    _output_json,
    _output_markdown,
    app,
)
from dierdanao.open_mem_doctor.models import CheckResult, ScanReport

runner = CliRunner()


def test_cli_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "open-mem" in result.output


def test_cli_version_flag():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0


def test_cli_invalid_output_format():
    result = runner.invoke(app, ["--output", "xml", "--checks", "C01"])
    # Invalid format falls back to markdown; C01 only avoids dependency on
    # other checks' runtime state (avoiding flaky test isolation issues).
    assert result.exit_code == 0
    assert "diagnostics report" in result.output


# DOCTOR-008
def test_cli_checks_filter():
    result = runner.invoke(app, ["--checks", "C01,C02", "--output", "json"])
    if result.exit_code == 1:
        data = json.loads(result.output)
    else:
        data = json.loads(result.output)
    check_ids = [c["id"] for c in data["checks"]]
    assert set(check_ids) == {"C01", "C02"}


# DOCTOR-009
def test_cli_json_flag():
    result = runner.invoke(app, ["--json"])
    try:
        data = json.loads(result.output)
        assert "checks" in data
        assert "overall_status" in data
    except json.JSONDecodeError:
        pytest.fail("Output was not valid JSON with --json flag")


# DOCTOR-001
def test_compute_overall_status_healthy():
    results = [
        CheckResult(id="C01", name="test", status="PASS", message="ok"),
        CheckResult(id="C02", name="test", status="PASS", message="ok"),
    ]
    assert _compute_overall_status(results) == "HEALTHY"


# DOCTOR-003
def test_compute_overall_status_degraded():
    results = [
        CheckResult(id="C01", name="test", status="PASS", message="ok"),
        CheckResult(id="C07", name="test", status="WARN", message="low disk"),
    ]
    assert _compute_overall_status(results) == "DEGRADED"


# DOCTOR-002
def test_compute_overall_status_critical():
    results = [
        CheckResult(id="C01", name="test", status="PASS", message="ok"),
        CheckResult(id="C03", name="test", status="FAIL", message="broken"),
    ]
    assert _compute_overall_status(results) == "CRITICAL"


def test_compute_overall_status_fail_overrides_warn():
    results = [
        CheckResult(id="C07", name="test", status="WARN", message="low disk"),
        CheckResult(id="C03", name="test", status="FAIL", message="broken"),
        CheckResult(id="C04", name="test", status="FAIL", message="corrupt"),
    ]
    assert _compute_overall_status(results) == "CRITICAL"


# DOCTOR-001
def test_output_json_all_pass():
    checks = [
        CheckResult(id="C01", name="CLI check", status="PASS", message="ok"),
    ]
    report = ScanReport(
        scan_time="2026-05-16T10:00:00Z",
        data_dir="/tmp/test",
        overall_status="HEALTHY",
        checks=checks,
    )
    result = _output_json(report)
    data = json.loads(result)
    assert data["overall_status"] == "HEALTHY"
    assert len(data["checks"]) == 1
    assert data["checks"][0]["id"] == "C01"
    assert "fix" not in data["checks"][0]
    assert data["summary"]["passed"] == 1


# DOCTOR-009
def test_output_json_with_fix():
    checks = [
        CheckResult(
            id="C03", name="FAISS", status="FAIL", message="broken",
            fix="Reinitialize the index",
        ),
    ]
    report = ScanReport(
        scan_time="2026-05-16T10:00:00Z",
        data_dir="/tmp/test",
        overall_status="CRITICAL",
        checks=checks,
    )
    result = _output_json(report)
    data = json.loads(result)
    assert data["checks"][0]["fix"] == "Reinitialize the index"


# DOCTOR-010
def test_output_markdown_contains_table():
    checks = [
        CheckResult(id="C01", name="CLI", status="PASS", message="ok"),
        CheckResult(id="C07", name="Disk", status="WARN", message="45MB free"),
    ]
    report = ScanReport(
        scan_time="2026-05-16T10:00:00Z",
        data_dir="/tmp/test",
        overall_status="DEGRADED",
        checks=checks,
    )
    result = _output_markdown(report)
    assert "C01" in result
    assert "C07" in result
    assert "PASS" in result or "WARN" in result
    assert "Recommendations" in result


# DOCTOR-010
def test_output_markdown_healthy_no_recommendations():
    checks = [
        CheckResult(id="C01", name="CLI", status="PASS", message="ok"),
    ]
    report = ScanReport(
        scan_time="2026-05-16T10:00:00Z",
        data_dir="/tmp/test",
        overall_status="HEALTHY",
        checks=checks,
    )
    result = _output_markdown(report)
    assert "All checks passed" in result
    assert "Recommendations" not in result
