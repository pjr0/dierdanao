import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import typer

from .checks import CHECKS_REGISTRY, resolve_data_dir, run_all_checks
from .models import ScanReport

app = typer.Typer(
    name="open-mem-doctor",
    help="Check the health of open-mem memory engine and satellite skills",
)


def _compute_overall_status(results) -> str:
    for r in results:
        if r.status == "FAIL":
            return "CRITICAL"
    for r in results:
        if r.status == "WARN":
            return "DEGRADED"
    return "HEALTHY"


def _output_json(report: ScanReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)


def _status_icon(status: str) -> str:
    return {"PASS": "PASS", "WARN": "WARN", "FAIL": "FAIL", "INFO": "INFO"}.get(
        status, "?"
    )


def _output_markdown(report: ScanReport) -> str:
    lines = []
    lines.append("# open-mem health diagnostics report")
    lines.append("")
    emoji_map = {"HEALTHY": "HEALTHY", "DEGRADED": "DEGRADED", "CRITICAL": "CRITICAL"}
    lines.append(
        f"- **Scan time**: {report.scan_time}"
    )
    lines.append(
        f"- **Data directory**: {report.data_dir}"
    )
    lines.append(
        f"- **Overall status**: {emoji_map.get(report.overall_status, report.overall_status)}"
        f" ({report.summary['passed']}/{report.summary['total']} passed, "
        f"{report.summary['warned']} warnings, {report.summary['failed']} failures)"
    )
    lines.append("")
    lines.append("| ID | Check | Status | Message |")
    lines.append("|---|---|---|---|")
    for c in report.checks:
        icon = _status_icon(c.status)
        lines.append(
            f"| {c.id} | {c.name} | {icon} | {c.message} |"
        )
    lines.append("")

    failed_checks = [c for c in report.checks if c.status == "FAIL"]
    warned_checks = [c for c in report.checks if c.status == "WARN"]
    if failed_checks or warned_checks:
        lines.append("### Recommendations")
        lines.append("")
        for c in failed_checks:
            fix_text = c.fix or "No automatic fix available"
            lines.append(f"- **{c.id}** (FAIL): {fix_text}")
        for c in warned_checks:
            fix_text = c.fix or "Monitor this item"
            lines.append(f"- **{c.id}** (WARN): {fix_text}")

    if report.overall_status == "HEALTHY":
        lines.append("")
        lines.append("All checks passed. open-mem is operating normally.")

    return "\n".join(lines)


@app.command()
def main(
    output: str = typer.Option(
        "json",
        "--output",
        help="Output format: json or markdown",
    ),
    open_mem_path: str = typer.Option(
        "open-mem",
        "--open-mem-path",
        help="Path to the open-mem executable",
    ),
    data_dir: Optional[str] = typer.Option(
        None,
        "--data-dir",
        help="Data directory (auto-detected if not specified)",
    ),
    checks: Optional[str] = typer.Option(
        None,
        "--checks",
        help="Comma-separated check IDs to run (e.g. C01,C02). Default: all",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        help="Show detailed diagnostic information",
    ),
    json_flag: bool = typer.Option(
        False,
        "--json",
        help="Force JSON output",
    ),
):
    check_ids = None
    if checks:
        check_ids = [c.strip().upper() for c in checks.split(",")]

    resolved_data_dir = resolve_data_dir(data_dir)
    results = run_all_checks(open_mem_path, resolved_data_dir, check_ids)

    scan_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    overall_status = _compute_overall_status(results)

    report = ScanReport(
        scan_time=scan_time,
        data_dir=str(resolved_data_dir),
        overall_status=overall_status,
        checks=results,
    )

    use_json = json_flag or output == "json"
    if use_json:
        typer.echo(_output_json(report))
    else:
        typer.echo(_output_markdown(report))

    if overall_status == "CRITICAL":
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
