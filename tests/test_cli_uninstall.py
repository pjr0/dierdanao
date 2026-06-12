import os
import shutil
import tempfile
from pathlib import Path

from typer.testing import CliRunner

from dierdanao.cli.main import app

runner = CliRunner()


def _create_fake_skills(base_dir: Path, skill_names: list[str]):
    """Create fake deployed skill directories for testing."""
    for name in skill_names:
        skill_dir = base_dir / name
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / "SKILL.md").write_text(f"# {name} skill")


def test_uninstall_removes_all_skills():
    """uninstall removes deployed skill directories from all tools."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # Deploy fake skills to opencode, claude-code, pi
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
        # All skill dirs should be gone
        for tool_dir in [".opencode/skills", ".claude/skills", ".pi/skills"]:
            for name in ["open-mem", "gap-detector", "contradiction-finder"]:
                assert not (tmp_path / tool_dir / name).exists(), (
                    f"{tool_dir}/{name} should have been removed"
                )


def test_uninstall_skip_missing():
    """uninstall handles missing skill directories without error."""
    with tempfile.TemporaryDirectory() as tmp:
        old_cwd = Path.cwd()
        os.chdir(tmp)
        try:
            result = runner.invoke(app, ["uninstall"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0


def test_uninstall_tool_flag():
    """--tool flag only removes skills from the specified tool."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for tool_dir in [".opencode/skills", ".claude/skills", ".pi/skills"]:
            _create_fake_skills(
                tmp_path / tool_dir,
                ["open-mem", "gap-detector"],
            )

        old_cwd = Path.cwd()
        os.chdir(tmp_path)
        try:
            result = runner.invoke(app, ["uninstall", "--tool", "claude-code"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        # Claude code skills should be removed
        assert not (tmp_path / ".claude/skills/open-mem").exists()
        # Other tools' skills should remain
        assert (tmp_path / ".opencode/skills/open-mem").exists()
        assert (tmp_path / ".pi/skills/open-mem").exists()


def test_uninstall_purge_data():
    """--purge-data removes .open-mem/ directory."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        data_dir = tmp_path / ".open-mem"
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "test.txt").write_text("data")

        old_cwd = Path.cwd()
        os.chdir(tmp_path)
        try:
            result = runner.invoke(app, ["uninstall", "--purge-data"])
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0
        assert not data_dir.exists()
