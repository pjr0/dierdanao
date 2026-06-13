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


# CLI-001: basic uninstall
# CLI-001

def test_uninstall_removes_all_skills():
    """CLI-001: uninstall removes all tool skill dirs"""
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


# CLI-002: --tool flag
# CLI-002

def test_uninstall_tool_flag():
    """CLI-002: --tool flag only removes specified tool"""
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


# CLI-003: --global flag
# CLI-003

def test_uninstall_global_flag(monkeypatch):
    """CLI-003: --global removes skills from global directories"""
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


# CLI-004: missing dirs
# CLI-004

def test_uninstall_skip_missing():
    """CLI-004: uninstall handles missing directories without error"""
    with tempfile.TemporaryDirectory() as tmp:
        old_cwd = Path.cwd()
        os.chdir(tmp)
        try:
            result = runner.invoke(app, ["uninstall"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0


# CLI-005: --purge-data interactive mode
# CLI-005

def test_uninstall_purge_data_interactive(monkeypatch):
    """CLI-005: --purge-data with empty string prompts interactive data removal"""
    with tempfile.TemporaryDirectory() as tmp_home:
        tmp_home_path = Path(tmp_home)
        monkeypatch.setattr(Path, "home", lambda: tmp_home_path)

        project_dir = tmp_home_path / "my-project"
        project_dir.mkdir(parents=True, exist_ok=True)
        project_data = project_dir / ".open-mem"
        project_data.mkdir(parents=True, exist_ok=True)
        (project_data / "test.txt").write_text("project data")

        global_data = tmp_home_path / ".open-mem" / "data"
        global_data.mkdir(parents=True, exist_ok=True)
        (global_data / "global.txt").write_text("global data")

        old_cwd = Path.cwd()
        os.chdir(project_dir)
        try:
            result = runner.invoke(app, ["uninstall", "--purge-data", ""], input="1\n")
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        assert not project_data.exists()
        assert global_data.exists()


def test_uninstall_purge_data_interactive_skip(monkeypatch):
    """CLI-005: interactive mode with 'skip' selection keeps all data"""
    with tempfile.TemporaryDirectory() as tmp_home:
        tmp_home_path = Path(tmp_home)
        monkeypatch.setattr(Path, "home", lambda: tmp_home_path)

        project_data = tmp_home_path / ".open-mem"
        project_data.mkdir(parents=True, exist_ok=True)
        (project_data / "test.txt").write_text("project data")

        old_cwd = Path.cwd()
        os.chdir(tmp_home_path)
        try:
            result = runner.invoke(app, ["uninstall", "--purge-data", ""], input="0\n")
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        assert project_data.exists()


# CLI-006: --purge-data project
# CLI-006

def test_uninstall_purge_data_project():
    """CLI-006: --purge-data project removes .open-mem/ directory"""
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


# CLI-006 (no data)
# CLI-006

def test_uninstall_purge_data_project_no_data():
    """CLI-006: --purge-data project does not error when no .open-mem/"""
    with tempfile.TemporaryDirectory() as tmp:
        old_cwd = Path.cwd()
        os.chdir(tmp)
        try:
            result = runner.invoke(app, ["uninstall", "--purge-data", "project"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0


# CLI-007: --purge-data global
# CLI-007

def test_uninstall_purge_data_global(monkeypatch):
    """CLI-007: --purge-data global removes ~/.open-mem/data/"""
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


# CLI-008: --purge-data both
# CLI-008

def test_uninstall_purge_data_both(monkeypatch):
    """CLI-008: --purge-data both removes both .open-mem/ and ~/.open-mem/data/"""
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


# CLI-009: --all
# CLI-009,CLI-012

def test_uninstall_all_flag(monkeypatch):
    """CLI-009,CLI-012: --all removes skills, data, and shows pip hint"""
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


# CLI-010: unknown tool
# CLI-010

def test_uninstall_unknown_tool():
    """CLI-010: unknown --tool value prints error and exits with code 1"""
    result = runner.invoke(app, ["uninstall", "--tool", "unknown-tool"])
    assert result.exit_code == 1
    assert "Unknown tool" in result.output


# CLI-011: restart message
# CLI-011

def test_uninstall_shows_restart_message():
    """CLI-011: uninstall outputs restart hint after completion"""
    with tempfile.TemporaryDirectory() as tmp:
        old_cwd = Path.cwd()
        os.chdir(tmp)
        try:
            result = runner.invoke(app, ["uninstall"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        assert "Restart your AI agent" in result.output
