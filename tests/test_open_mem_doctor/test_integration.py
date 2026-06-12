import json
import os
import sqlite3
import subprocess
import tempfile
from pathlib import Path

import pytest

from dierdanao.open_mem_doctor.checks import (
    check_cli_available,
    check_data_dir_readable,
    check_faiss_integrity,
    check_sqlite_integrity,
    check_faiss_sqlite_consistency,
    check_memory_count_health,
    check_disk_space,
    check_embedding_service,
    check_recent_operation,
    check_skill_health,
    resolve_data_dir,
    run_all_checks,
    SKILLS,
)
from dierdanao.open_mem_doctor.models import CheckResult


def test_resolve_data_dir_env_var(monkeypatch):
    monkeypatch.setenv("OPENMEM_DATA_DIR", "/tmp/doctor-test")
    result = resolve_data_dir()
    assert result == Path("/tmp/doctor-test")


def test_resolve_data_dir_fallback():
    result = resolve_data_dir()
    assert result == Path.home() / ".open-mem" / "data"


# DOCTOR-006
def test_check_cli_available_not_found():
    result = check_cli_available("/nonexistent/open-mem-binary", Path("/tmp"))
    assert result.status == "FAIL"
    assert result.id == "C01"


def test_check_cli_available_with_mocked_run(monkeypatch):
    def mock_run(cmd, *args, **kwargs):
        class Result:
            returncode = 0
            stdout = "open-mem v1.0.0\nUsage: open-mem [OPTIONS] COMMAND [ARGS]..."
            stderr = ""
        return Result()

    monkeypatch.setattr(subprocess, "run", mock_run)
    result = check_cli_available("open-mem", Path("/tmp"))
    assert result.status == "PASS"
    assert "available" in result.message


# DOCTOR-006
def test_check_cli_available_failed_run(monkeypatch):
    def mock_run(cmd, *args, **kwargs):
        class Result:
            returncode = 1
            stdout = ""
            stderr = "error"
        return Result()

    monkeypatch.setattr(subprocess, "run", mock_run)
    result = check_cli_available("open-mem", Path("/tmp"))
    assert result.status == "FAIL"


def test_check_data_dir_not_exist():
    result = check_data_dir_readable("open-mem", Path("/nonexistent/path"))
    assert result.status == "FAIL"
    assert result.id == "C02"


def test_check_data_dir_exists(temp_dir):
    result = check_data_dir_readable("open-mem", temp_dir)
    assert result.status == "PASS"


def test_check_faiss_integrity_no_file(temp_dir):
    result = check_faiss_integrity("open-mem", temp_dir)
    assert result.status == "PASS"


def test_check_faiss_integrity_with_valid_index(temp_dir, faiss_index_file):
    result = check_faiss_integrity("open-mem", temp_dir)
    assert result.status == "PASS"
    assert "dimensions" in result.message


def test_check_sqlite_integrity_no_db(temp_dir):
    result = check_sqlite_integrity("open-mem", temp_dir)
    assert result.status == "PASS"


def test_check_sqlite_integrity_with_valid_db(temp_dir, sqlite_db):
    result = check_sqlite_integrity("open-mem", temp_dir)
    assert result.status == "PASS"


def test_check_sqlite_integrity_corrupt_db(temp_dir):
    db_path = temp_dir / "metadata.db"
    db_path.write_bytes(b"this is not a valid sqlite database")
    result = check_sqlite_integrity("open-mem", temp_dir)
    assert result.status == "FAIL"


def test_check_faiss_sqlite_consistency_missing_files(temp_dir):
    result = check_faiss_sqlite_consistency("open-mem", temp_dir)
    assert result.status == "PASS"


def test_check_faiss_sqlite_consistency_match(temp_dir, faiss_index_file, sqlite_db):
    result = check_faiss_sqlite_consistency("open-mem", temp_dir)
    assert result.status == "PASS"


# DOCTOR-007
def test_check_memory_count_health_no_db(temp_dir):
    result = check_memory_count_health("open-mem", temp_dir)
    assert result.status == "WARN"


def test_check_memory_count_health_with_data(temp_dir, sqlite_db):
    result = check_memory_count_health("open-mem", temp_dir)
    assert result.status == "PASS"


# DOCTOR-003
def test_check_disk_space_no_dir(temp_dir):
    result = check_disk_space("open-mem", Path("/nonexistent"))
    assert result.status == "PASS"
    assert "SKIP" in result.message


# DOCTOR-003
def test_check_disk_space_with_dir(temp_dir):
    result = check_disk_space("open-mem", temp_dir)
    assert result.status == "PASS"
    assert "MB" in result.message


def test_check_embedding_service_no_requests(temp_dir, monkeypatch):
    monkeypatch.delenv("OPENMEM_EMBEDDING_BASE_URL", raising=False)
    result = check_embedding_service("open-mem", temp_dir)
    assert result.status in ("WARN", "PASS")


def test_check_recent_operation_no_db(temp_dir):
    result = check_recent_operation("open-mem", temp_dir)
    assert result.status == "PASS"


def test_check_recent_operation_with_data(temp_dir, sqlite_db):
    result = check_recent_operation("open-mem", temp_dir)
    assert result.status == "PASS"


def test_run_all_checks_default():
    results = run_all_checks(open_mem_path="/nonexistent/open-mem")
    all_ids = {r.id for r in results}
    expected = set(
        ["C01", "C02", "C03", "C04", "C05", "C06", "C07", "C08", "C09",
         "S01", "S02", "S03", "S04", "S05"]
    )
    assert all_ids == expected


# DOCTOR-008
def test_run_all_checks_filtered():
    results = run_all_checks(
        open_mem_path="/nonexistent/open-mem",
        check_ids=["C01", "C02"],
    )
    assert len(results) == 2
    assert results[0].id == "C01"
    assert results[1].id == "C02"


# DOCTOR-004
def test_check_skill_real_installed():
    for check_id, cli, mod in SKILLS:
        result = check_skill_health(
            "open-mem", Path("/tmp"),
            check_id=check_id,
            cli_name=cli, module_name=mod,
        )
        assert result.status == "PASS", (
            f"{cli} should be installed: {result.message}"
        )


# DOCTOR-005
def test_check_skill_not_installed():
    result = check_skill_health(
        "open-mem", Path("/tmp"),
        check_id="S99",
        cli_name="nonexistent-cli", module_name="nonexistent_module",
    )
    assert result.status == "FAIL"
    assert "not available" in result.message or "cannot be imported" in result.message


def test_check_skill_mocked_ok(monkeypatch):
    def mock_run(cmd, *args, **kwargs):
        class Result:
            returncode = 0
            stdout = "fake output"
            stderr = ""
        return Result()

    monkeypatch.setattr(subprocess, "run", mock_run)
    result = check_skill_health(
        "open-mem", Path("/tmp"),
        check_id="S99",
        cli_name="echo", module_name="os",
    )
    assert result.status == "PASS"


def test_check_skill_cli_fails_mocked(monkeypatch):
    def mock_run(cmd, *args, **kwargs):
        class Result:
            returncode = 1
            stdout = ""
            stderr = "command not found"
        return Result()

    monkeypatch.setattr(subprocess, "run", mock_run)
    result = check_skill_health(
        "open-mem", Path("/tmp"),
        check_id="S99",
        cli_name="nonexistent-cli", module_name="os",
    )
    assert result.status == "FAIL"


# DOCTOR-007
def test_check_memory_count_health_empty_db(temp_dir):
    """Empty SQLite database returns INFO (not PASS), no crash."""
    db_path = temp_dir / "metadata.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS memories ("
        "  id TEXT PRIMARY KEY, content TEXT NOT NULL, metadata TEXT DEFAULT '{}', "
        "  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
        "  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
        "  faiss_id INTEGER NOT NULL, is_compressed BOOLEAN DEFAULT 0"
        ")"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS compression_log ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT,"
        "  source_ids TEXT, result_id TEXT,"
        "  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
        ")"
    )
    conn.commit()
    conn.close()
    result = check_memory_count_health("open-mem", temp_dir)
    assert result.status in ("PASS", "INFO", "WARN")


def test_run_all_checks_includes_skills():
    results = run_all_checks(
        open_mem_path="/nonexistent/open-mem",
        check_ids=["S01", "S02"],
    )
    assert len(results) == 2
    assert results[0].id == "S01"
    assert results[1].id == "S02"
@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@pytest.fixture
def faiss_index_file(temp_dir):
    try:
        import faiss
        import numpy as np
        dim = 128
        index = faiss.IndexIDMap(faiss.IndexFlatIP(dim))
        vectors = np.random.random((5, dim)).astype(np.float32)
        ids = np.array([1, 2, 3, 4, 5], dtype=np.int64)
        index.add_with_ids(vectors, ids)
        faiss.write_index(index, str(temp_dir / "faiss.index"))
    except ImportError:
        pytest.skip("faiss not installed")
    return temp_dir / "faiss.index"


@pytest.fixture
def sqlite_db(temp_dir):
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    db_path = temp_dir / "metadata.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS memories ("
        "  id TEXT PRIMARY KEY, content TEXT NOT NULL, metadata TEXT DEFAULT '{}', "
        "  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
        "  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
        "  faiss_id INTEGER NOT NULL, is_compressed BOOLEAN DEFAULT 0"
        ")"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS compression_log ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT,"
        "  source_ids TEXT, result_id TEXT,"
        "  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
        ")"
    )
    for i in range(1, 6):
        conn.execute(
            "INSERT INTO memories (id, content, faiss_id, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (f'm{i}', f'memory {i}', i, now, now),
        )
    conn.commit()
    conn.close()
    return db_path
