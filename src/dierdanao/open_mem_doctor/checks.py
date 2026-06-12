import os
import shutil
import sqlite3
import subprocess
import sys
from functools import partial
from pathlib import Path
from typing import Optional

from .models import CheckResult

CHECKS_REGISTRY = [
    "C01", "C02", "C03", "C04", "C05", "C06", "C07", "C08", "C09",
    "S01", "S02", "S03", "S04", "S05",
]

# Each skill entry: (check_id, cli_command, python_module)
SKILLS = [
    ("S01", "contradiction-finder", "contradiction_finder"),
    ("S02", "gap-detector",          "gap_detector"),
    ("S03", "hypothesis-generator",  "hypothesis_generator"),
    ("S04", "knowledge-linker",      "knowledge_linker"),
    ("S05", "knowledge-synthesis",   "knowledge_synthesis"),
]


def resolve_data_dir(data_dir: Optional[str] = None) -> Path:
    env_dir = os.getenv("OPENMEM_DATA_DIR")
    if env_dir:
        return Path(env_dir)
    if data_dir:
        return Path(data_dir)
    cwd = Path.cwd()
    for parent in [cwd] + list(cwd.parents):
        candidate = parent / ".open-mem"
        if candidate.is_dir():
            return candidate.resolve()
    return Path.home() / ".open-mem" / "data"


def check_skill_health(
    open_mem_path: str,
    data_dir: Path,
    *,
    check_id: str,
    cli_name: str,
    module_name: str,
) -> CheckResult:
    from importlib.metadata import version, PackageNotFoundError
    skill_label = cli_name.replace("-", " ").title()

    try:
        cli_result = subprocess.run(
            [cli_name, "--help"],
            capture_output=True, text=True, timeout=10,
        )
        cli_ok = cli_result.returncode == 0
    except FileNotFoundError:
        cli_ok = False

    if not cli_ok:
        return CheckResult(
            id=check_id, name=f"Skill: {skill_label}",
            status="FAIL",
            message=f"CLI command '{cli_name}' not available",
            fix="Reinstall: pip install -e .",
        )

    try:
        import_result = subprocess.run(
            [sys.executable, "-c", f"from dierdanao import {module_name}"],
            capture_output=True, text=True, timeout=10,
        )
        import_ok = import_result.returncode == 0
    except FileNotFoundError:
        import_ok = False

    if not import_ok:
        return CheckResult(
            id=check_id, name=f"Skill: {skill_label}",
            status="FAIL",
            message=f"Module 'dierdanao.{module_name}' cannot be imported",
            fix="Reinstall: pip install -e .",
        )

    try:
        pkg_version = version("dierdanao")
    except PackageNotFoundError:
        pkg_version = "unknown"

    return CheckResult(
        id=check_id, name=f"Skill: {skill_label}",
        status="PASS",
        message=f"dierdanao {pkg_version}, CLI OK, import OK",
    )


def run_all_checks(
    open_mem_path: str = "open-mem",
    data_dir: Optional[str] = None,
    check_ids: Optional[list[str]] = None,
) -> list[CheckResult]:
    results = []
    resolved_data_dir = resolve_data_dir(data_dir)

    if check_ids is None:
        check_ids = CHECKS_REGISTRY

    check_map: dict = {
        "C01": check_cli_available,
        "C02": check_data_dir_readable,
        "C03": check_faiss_integrity,
        "C04": check_sqlite_integrity,
        "C05": check_faiss_sqlite_consistency,
        "C06": check_memory_count_health,
        "C07": check_disk_space,
        "C08": check_embedding_service,
        "C09": check_recent_operation,
    }

    for check_id, cli_name, module_name in SKILLS:
        check_map[check_id] = partial(
            check_skill_health,
            check_id=check_id,
            cli_name=cli_name,
            module_name=module_name,
        )

    for cid in check_ids:
        fn = check_map.get(cid)
        if fn:
            results.append(fn(open_mem_path, resolved_data_dir))

    return results


def check_cli_available(open_mem_path: str, data_dir: Path) -> CheckResult:
    import subprocess
    try:
        result = subprocess.run(
            [open_mem_path, "--help"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            first_line = result.stdout.split("\n")[0].strip() if result.stdout else ""
            return CheckResult(
                id="C01",
                name="open-mem CLI availability",
                status="PASS",
                message=f"open-mem CLI is available ({first_line[:60]})",
            )
        else:
            return CheckResult(
                id="C01",
                name="open-mem CLI availability",
                status="FAIL",
                message=f"open-mem CLI returned exit code {result.returncode}",
                fix="Ensure open-mem is installed and accessible in PATH",
            )
    except FileNotFoundError:
        return CheckResult(
            id="C01",
            name="open-mem CLI availability",
            status="FAIL",
            message=f"open-mem executable not found at '{open_mem_path}'",
            fix="Install open-mem or specify the correct path via --open-mem-path",
        )
    except subprocess.TimeoutExpired:
        return CheckResult(
            id="C01",
            name="open-mem CLI availability",
            status="FAIL",
            message="open-mem CLI timed out after 10s",
            fix="Check if open-mem is hung or unresponsive",
        )


def check_data_dir_readable(open_mem_path: str, data_dir: Path) -> CheckResult:
    if not data_dir.exists():
        return CheckResult(
            id="C02",
            name="Data directory readability",
            status="FAIL",
            message=f"Data directory does not exist: {data_dir}",
            fix="Run 'open-mem init' to initialize the data directory",
        )
    if not os.access(str(data_dir), os.R_OK):
        return CheckResult(
            id="C02",
            name="Data directory readability",
            status="FAIL",
            message=f"Data directory exists but is not readable: {data_dir}",
            fix="Check directory permissions",
        )
    return CheckResult(
        id="C02",
        name="Data directory readability",
        status="PASS",
        message=f"Data directory exists and is readable: {data_dir}",
    )


def check_faiss_integrity(open_mem_path: str, data_dir: Path) -> CheckResult:
    faiss_path = data_dir / "faiss.index"
    if not faiss_path.exists():
        return CheckResult(
            id="C03",
            name="FAISS index integrity",
            status="PASS",
            message="No FAISS index file found (empty memory bank is valid)",
        )
    try:
        import faiss
        index = faiss.read_index(str(faiss_path))
        return CheckResult(
            id="C03",
            name="FAISS index integrity",
            status="PASS",
            message=f"FAISS index loaded successfully ({index.d} dimensions, {index.ntotal} vectors)",
        )
    except ImportError:
        return CheckResult(
            id="C03",
            name="FAISS index integrity",
            status="WARN",
            message="faiss Python package not available, skipping FAISS check",
        )
    except Exception as e:
        return CheckResult(
            id="C03",
            name="FAISS index integrity",
            status="FAIL",
            message=f"FAISS index could not be loaded: {e}",
            fix="Try reinitializing the index with 'open-mem init' or restore from backup",
        )


def check_sqlite_integrity(open_mem_path: str, data_dir: Path) -> CheckResult:
    db_path = data_dir / "metadata.db"
    if not db_path.exists():
        return CheckResult(
            id="C04",
            name="SQLite database integrity",
            status="PASS",
            message="No SQLite database found (empty memory bank is valid)",
        )
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.execute("PRAGMA integrity_check")
        row = cursor.fetchone()
        conn.close()
        if row and row[0] == "ok":
            return CheckResult(
                id="C04",
                name="SQLite database integrity",
                status="PASS",
                message="SQLite database integrity check passed",
            )
        else:
            detail = row[0] if row else "unknown error"
            return CheckResult(
                id="C04",
                name="SQLite database integrity",
                status="FAIL",
                message=f"SQLite database integrity check failed: {detail}",
                fix="Restore metadata.db from backup or reinitialize with 'open-mem init'",
            )
    except sqlite3.DatabaseError as e:
        return CheckResult(
            id="C04",
            name="SQLite database integrity",
            status="FAIL",
            message=f"SQLite database error: {e}",
            fix="Restore metadata.db from backup or reinitialize",
        )


def check_faiss_sqlite_consistency(open_mem_path: str, data_dir: Path) -> CheckResult:
    faiss_path = data_dir / "faiss.index"
    db_path = data_dir / "metadata.db"

    if not faiss_path.exists() or not db_path.exists():
        return CheckResult(
            id="C05",
            name="FAISS vs SQLite consistency",
            status="PASS",
            message="SKIP: one or both data stores absent",
        )

    try:
        import faiss
        index = faiss.read_index(str(faiss_path))
        faiss_count = index.ntotal
    except Exception:
        return CheckResult(
            id="C05",
            name="FAISS vs SQLite consistency",
            status="PASS",
            message="SKIP: cannot read FAISS index",
        )

    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.execute("SELECT COUNT(*) FROM memories")
        sqlite_count = cursor.fetchone()[0]
        conn.close()
    except sqlite3.DatabaseError:
        return CheckResult(
            id="C05",
            name="FAISS vs SQLite consistency",
            status="PASS",
            message="SKIP: cannot query SQLite database",
        )

    if faiss_count == sqlite_count:
        return CheckResult(
            id="C05",
            name="FAISS vs SQLite consistency",
            status="PASS",
            message=f"FAISS ({faiss_count}) and SQLite ({sqlite_count}) counts match",
        )
    else:
        return CheckResult(
            id="C05",
            name="FAISS vs SQLite consistency",
            status="WARN",
            message=f"FAISS ({faiss_count}) and SQLite ({sqlite_count}) counts differ",
            fix="Run 'open-mem reindex' or reinitialize to realign data stores",
        )


def check_memory_count_health(open_mem_path: str, data_dir: Path) -> CheckResult:
    db_path = data_dir / "metadata.db"
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.execute("SELECT COUNT(*) FROM memories")
        count = cursor.fetchone()[0]
        cursor2 = conn.execute(
            "SELECT COUNT(*) FROM compression_log"
        )
        compressed = cursor2.fetchone()[0]
        conn.close()
    except (sqlite3.DatabaseError, sqlite3.OperationalError) as e:
        return CheckResult(
            id="C06",
            name="Memory count health",
            status="WARN",
            message=f"Unable to query memory count: {e}",
        )

    return CheckResult(
        id="C06",
        name="Memory count health",
        status="PASS",
        message=f"{count} memories ({compressed} compressed)",
    )


def check_disk_space(open_mem_path: str, data_dir: Path) -> CheckResult:
    if not data_dir.exists():
        return CheckResult(
            id="C07",
            name="Disk space",
            status="PASS",
            message="SKIP: data directory does not exist",
        )
    try:
        usage = shutil.disk_usage(str(data_dir))
        free_mb = usage.free / (1024 * 1024)
        if free_mb >= 100:
            return CheckResult(
                id="C07",
                name="Disk space",
                status="PASS",
                message=f"{free_mb:.0f}MB free (>= 100MB recommended)",
            )
        else:
            return CheckResult(
                id="C07",
                name="Disk space",
                status="WARN",
                message=f"{free_mb:.0f}MB free, below recommended 100MB threshold",
                fix="Free up disk space or move data directory to a partition with more space",
            )
    except OSError as e:
        return CheckResult(
            id="C07",
            name="Disk space",
            status="WARN",
            message=f"Unable to check disk space: {e}",
        )


def check_embedding_service(open_mem_path: str, data_dir: Path) -> CheckResult:
    import json
    config_path = data_dir / "config.json"
    base_url = os.getenv("OPENMEM_EMBEDDING_BASE_URL", "")
    if not base_url:
        if config_path.exists():
            try:
                with open(config_path) as f:
                    config = json.load(f)
                base_url = config.get("embedding", {}).get("base_url", "")
            except (json.JSONDecodeError, OSError):
                pass
    if not base_url:
        base_url = os.getenv("OPENMEM_EMBEDDING_BASE_URL", "http://localhost:8080/v1")

    try:
        import requests
        url = base_url.rstrip("/") + "/models"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            return CheckResult(
                id="C08",
                name="Embedding service connectivity",
                status="PASS",
                message=f"Embedding service reachable at {base_url} (HTTP 200)",
            )
        else:
            return CheckResult(
                id="C08",
                name="Embedding service connectivity",
                status="WARN",
                message=f"Embedding service returned HTTP {resp.status_code}",
                fix="Check if the embedding service is running at the configured URL",
            )
    except ImportError:
        return CheckResult(
            id="C08",
            name="Embedding service connectivity",
            status="WARN",
            message="requests package not available, skipping embedding check",
        )
    except Exception as e:
        return CheckResult(
            id="C08",
            name="Embedding service connectivity",
            status="WARN",
            message=f"Embedding service unreachable: {e}",
            fix="Ensure the embedding service is running",
        )


def check_recent_operation(open_mem_path: str, data_dir: Path) -> CheckResult:
    from datetime import datetime, timezone
    db_path = data_dir / "metadata.db"
    if not db_path.exists():
        return CheckResult(
            id="C09",
            name="Recent operation time",
            status="PASS",
            message="No database — no memory operations recorded",
        )
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.execute(
            "SELECT MAX(created_at) FROM (SELECT created_at FROM memories "
            "UNION SELECT created_at FROM compression_log)"
        )
        latest = cursor.fetchone()[0]
        conn.close()
        if latest is None:
            return CheckResult(
                id="C09",
                name="Recent operation time",
                status="PASS",
                message="No memories found (recent operation check not applicable)",
            )
        # SQLite CURRENT_TIMESTAMP stores naive UTC; handle both naive and Z-suffixed
        latest = latest.replace("Z", "+00:00")
        latest_dt = datetime.fromisoformat(latest)
        if latest_dt.tzinfo is None:
            latest_dt = latest_dt.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        delta_days = (now - latest_dt).days
        if delta_days <= 7:
            return CheckResult(
                id="C09",
                name="Recent operation time",
                status="PASS",
                message=f"Last memory operation {delta_days} day(s) ago ({latest})",
            )
        else:
            return CheckResult(
                id="C09",
                name="Recent operation time",
                status="INFO",
                message=f"Last memory operation {delta_days} day(s) ago ({latest})",
            )
    except (sqlite3.DatabaseError, ValueError) as e:
        return CheckResult(
            id="C09",
            name="Recent operation time",
            status="WARN",
            message=f"Unable to check recent operations: {e}",
        )
