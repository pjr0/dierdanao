import os
import shutil
import tempfile
from pathlib import Path

import pytest
from typer.testing import CliRunner

from dierdanao.cli.main import app

runner = CliRunner()


def _create_fake_skills(base_dir: Path, skill_names: list[str]):
    """Create fake deployed skill directories for testing."""
    for name in skill_names:
        skill_dir = base_dir / name
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / "SKILL.md").write_text(f"# {name} skill")


# UNINSTALL-001: basic uninstall
# UNINSTALL-001

def test_uninstall_removes_all_skills():
    """UNINSTALL-001: uninstall removes all tool skill dirs"""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for tool_dir in [".opencode/skills", ".claude/skills", ".pi/skills"]:
            _create_fake_skills(
                tmp_path / tool_dir,
                ["open-mem", "gap-detector", "contradiction-finder"],
            )

        old_cwd = Path.cwd()
        os.chdir(tmp_path)
        try:
            result = runner.invoke(app, ["uninstall"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        for tool_dir in [".opencode/skills", ".claude/skills", ".pi/skills"]:
            for name in ["open-mem", "gap-detector", "contradiction-finder"]:
                assert not (tmp_path / tool_dir / name).exists()


# UNINSTALL-002: --tool flag
# UNINSTALL-002

def test_uninstall_tool_flag():
    """UNINSTALL-002: --tool flag only removes specified tool"""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for tool_dir in [".opencode/skills", ".claude/skills", ".pi/skills"]:
            _create_fake_skills(tmp_path / tool_dir, ["open-mem"])

        old_cwd = Path.cwd()
        os.chdir(tmp_path)
        try:
            result = runner.invoke(app, ["uninstall", "--tool", "claude-code"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        assert not (tmp_path / ".claude/skills/open-mem").exists()
        assert (tmp_path / ".opencode/skills/open-mem").exists()
        assert (tmp_path / ".pi/skills/open-mem").exists()


# UNINSTALL-003: --global flag
# UNINSTALL-003

def test_uninstall_global_flag(monkeypatch):
    """UNINSTALL-003: --global removes skills from global directories"""
    with tempfile.TemporaryDirectory() as tmp_home:
        tmp_home_path = Path(tmp_home)
        monkeypatch.setattr(Path, "home", lambda: tmp_home_path)

        global_path = tmp_home_path / ".claude" / "skills"
        _create_fake_skills(global_path, ["open-mem"])

        with tempfile.TemporaryDirectory() as cwd_tmp:
            old_cwd = Path.cwd()
            os.chdir(cwd_tmp)
            try:
                result = runner.invoke(app, ["uninstall", "--global", "--tool", "claude-code"])
            finally:
                os.chdir(old_cwd)

        assert result.exit_code == 0
        assert not (global_path / "open-mem").exists()


# UNINSTALL-004: missing dirs
# UNINSTALL-004

def test_uninstall_skip_missing():
    """UNINSTALL-004: uninstall handles missing directories without error"""
    with tempfile.TemporaryDirectory() as tmp:
        old_cwd = Path.cwd()
        os.chdir(tmp)
        try:
            result = runner.invoke(app, ["uninstall"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0


# UNINSTALL-006: --purge-data project
# UNINSTALL-006

def test_uninstall_purge_data_project():
    """UNINSTALL-006: --purge-data project removes .open-mem/ directory"""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        data_dir = tmp_path / ".open-mem"
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "test.txt").write_text("data")

        old_cwd = Path.cwd()
        os.chdir(tmp_path)
        try:
            result = runner.invoke(app, ["uninstall", "--purge-data", "project"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        assert not data_dir.exists()


# UNINSTALL-006 (no data)
# UNINSTALL-006

def test_uninstall_purge_data_project_no_data():
    """UNINSTALL-006: --purge-data project does not error when no .open-mem/"""
    with tempfile.TemporaryDirectory() as tmp:
        old_cwd = Path.cwd()
        os.chdir(tmp)
        try:
            result = runner.invoke(app, ["uninstall", "--purge-data", "project"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0


# UNINSTALL-007: --purge-data global
# UNINSTALL-007

def test_uninstall_purge_data_global(monkeypatch):
    """UNINSTALL-007: --purge-data global removes ~/.open-mem/data/"""
    with tempfile.TemporaryDirectory() as tmp_home:
        tmp_home_path = Path(tmp_home)
        monkeypatch.setattr(Path, "home", lambda: tmp_home_path)

        global_data = tmp_home_path / ".open-mem" / "data"
        global_data.mkdir(parents=True, exist_ok=True)
        (global_data / "test.txt").write_text("global data")

        old_cwd = Path.cwd()
        os.chdir(tmp_home_path)
        try:
            result = runner.invoke(app, ["uninstall", "--purge-data", "global"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        assert not global_data.exists()


# UNINSTALL-008: --purge-data both
# UNINSTALL-008

def test_uninstall_purge_data_both(monkeypatch):
    """UNINSTALL-008: --purge-data both removes both .open-mem/ and ~/.open-mem/data/"""
    with tempfile.TemporaryDirectory() as tmp_home:
        tmp_home_path = Path(tmp_home)
        monkeypatch.setattr(Path, "home", lambda: tmp_home_path)

        # Create both project-level and global data
        project_data = tmp_home_path / ".open-mem"
        project_data.mkdir(parents=True, exist_ok=True)
        (project_data / "test.txt").write_text("project data")

        global_data = tmp_home_path / ".open-mem" / "data"
        global_data.mkdir(parents=True, exist_ok=True)
        (global_data / "test.txt").write_text("global data")

        old_cwd = Path.cwd()
        os.chdir(tmp_home_path)
        try:
            result = runner.invoke(app, ["uninstall", "--purge-data", "both"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        assert not project_data.exists()
        assert not global_data.exists()


# UNINSTALL-009: --all
# UNINSTALL-009,UNINSTALL-012

def test_uninstall_all_flag(monkeypatch):
    """UNINSTALL-009,UNINSTALL-012: --all removes skills, data, and shows pip hint"""
    with tempfile.TemporaryDirectory() as tmp_home:
        tmp_home_path = Path(tmp_home)
        monkeypatch.setattr(Path, "home", lambda: tmp_home_path)

        # --all removes from global dirs
        global_path = tmp_home_path / ".claude" / "skills"
        _create_fake_skills(global_path, ["open-mem"])
        (tmp_home_path / ".open-mem").mkdir(parents=True, exist_ok=True)

        old_cwd = Path.cwd()
        os.chdir(tmp_home_path)
        try:
            result = runner.invoke(app, ["uninstall", "--all"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        assert not (global_path / "open-mem").exists()
        assert not (tmp_home_path / ".open-mem").exists()
        assert "pip uninstall" in result.output


# UNINSTALL-010: unknown tool
# UNINSTALL-010

def test_uninstall_unknown_tool():
    """UNINSTALL-010: unknown --tool value prints error and exits with code 1"""
    result = runner.invoke(app, ["uninstall", "--tool", "unknown-tool"])
    assert result.exit_code == 1
    assert "Unknown tool" in result.output


# UNINSTALL-011: restart message
# UNINSTALL-011

def test_uninstall_shows_restart_message():
    """UNINSTALL-011: uninstall outputs restart hint after completion"""
    with tempfile.TemporaryDirectory() as tmp:
        old_cwd = Path.cwd()
        os.chdir(tmp)
        try:
            result = runner.invoke(app, ["uninstall"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        assert "Restart your AI agent" in result.output
