import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

import requests
import typer

from dierdanao import __version__
from dierdanao.cli.update_cache import (
    UpdateState,
    check_for_update,
    is_update_check_disabled,
    read_cache,
    write_cache,
)

app = typer.Typer(
    name="dierdanao",
    help="Second Brain — memory engine ecosystem management",
)


@app.callback()
def main():
    """Second Brain — memory engine ecosystem management"""
    if is_update_check_disabled():
        return
    latest = check_for_update(__version__)
    if latest:
        state = read_cache()
        if state.notified:
            return
        state.notified = True
        write_cache(state)
        typer.secho(
            f"\ndierdanao {latest} available (current {__version__}). "
            f"Run 'dierdanao update' to upgrade.",
            err=True,
            fg=typer.colors.YELLOW,
        )

TOOL_PATHS = {
    "opencode": {
        "project": ".opencode/skills",
        "global": lambda: Path.home() / ".config" / "opencode" / "skills",
    },
    "claude-code": {
        "project": ".claude/skills",
        "global": lambda: Path.home() / ".claude" / "skills",
    },
    "pi": {
        "project": ".pi/skills",
        "global": lambda: Path.home() / ".pi" / "agent" / "skills",
    },
}


def _get_skill_names() -> list[str]:
    """Return skill names from the bundled skills/ directory."""
    from importlib.resources import files
    skills_dir = files("dierdanao") / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(d.name for d in skills_dir.iterdir() if d.is_dir())


def _deploy_skill(skill_name: str, dest_dir: Path, force: bool) -> bool:
    """Deploy one SKILL.md to target directory. Returns True if copied."""
    from importlib.resources import files
    src = files("dierdanao") / "skills" / skill_name / "SKILL.md"
    if not src.is_file():
        return False
    dest = dest_dir / skill_name / "SKILL.md"
    if dest.exists() and not force:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(str(src), str(dest))
    return True


def _deploy_all(dest_dir: Path, force: bool) -> dict[str, str]:
    """Deploy all skills. Returns {skill_name: status}."""
    results = {}
    for skill_name in _get_skill_names():
        copied = _deploy_skill(skill_name, dest_dir, force)
        if copied:
            results[skill_name] = "copied"
        elif (dest_dir / skill_name / "SKILL.md").exists():
            results[skill_name] = "exists"
        else:
            results[skill_name] = "failed"
    return results


@app.command(name="init")
def init(
    global_install: bool = typer.Option(
        False, "--global", help="Install to global skill directories"
    ),
    tool: str = typer.Option(
        None, "--tool", help="Target tool: opencode, claude-code, pi (default: all)"
    ),
    force: bool = typer.Option(
        False, "--force", help="Overwrite existing SKILL.md files"
    ),
):
    """Deploy SKILL.md files to AI coding agent skill directories."""
    tools = [tool] if tool else list(TOOL_PATHS.keys())

    for t in tools:
        if t not in TOOL_PATHS:
            typer.secho(f"Unknown tool: {t}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1)

        if global_install:
            dest = TOOL_PATHS[t]["global"]()
        else:
            dest = Path.cwd() / TOOL_PATHS[t]["project"]

        results = _deploy_all(dest, force)

        typer.secho(f"\n[{t}] {dest}", fg=typer.colors.BLUE, bold=True)
        for skill_name, status in results.items():
            if status == "copied":
                typer.secho(f"  ✓ {skill_name}", fg=typer.colors.GREEN)
            elif status == "exists":
                typer.secho(f"  - {skill_name} (already exists)", fg=typer.colors.YELLOW)
            else:
                typer.secho(f"  ✗ {skill_name} (failed)", fg=typer.colors.RED)

    typer.secho("\nDone. Restart your AI agent to load new skills.", bold=True)


@app.command(name="uninstall")
def uninstall(
    global_install: bool = typer.Option(
        False, "--global", help="Remove from global skill directories"
    ),
    tool: str = typer.Option(
        None, "--tool", help="Target tool: opencode, claude-code, pi (default: all)"
    ),
    purge_data: Optional[str] = typer.Option(
        None, "--purge-data",
        help="Delete memory data: project, global, both, or pass empty string for interactive prompt"
    ),
    all_remove: bool = typer.Option(
        False, "--all", help="Remove skills, data, and show pip uninstall hint"
    ),
):
    """Remove deployed SKILL.md files from AI coding agent skill directories."""
    tools = [tool] if tool else list(TOOL_PATHS.keys())

    for t in tools:
        if t not in TOOL_PATHS:
            typer.secho(f"Unknown tool: {t}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1)

        if global_install or all_remove:
            dest = TOOL_PATHS[t]["global"]()
        else:
            dest = Path.cwd() / TOOL_PATHS[t]["project"]

        _remove_all(dest)

    if purge_data is not None:
        _remove_data(purge_data)
    elif all_remove:
        _remove_data("project")

    if all_remove:
        typer.secho("\nRun 'pip uninstall dierdanao -y' to fully remove the package.", bold=True)

    typer.secho("\nDone. Restart your AI agent to apply changes.", bold=True)


@app.command(name="update")
def update(
    check_only: bool = typer.Option(
        False, "--check-only", help="Only check for updates, don't upgrade"
    ),
):
    """Check for updates and upgrade dierdanao to the latest version."""
    try:
        resp = requests.get("https://pypi.org/pypi/dierdanao/json", timeout=5)
        if resp.status_code != 200:
            typer.secho("Unable to check for updates. Please check your network connection.", err=True)
            raise typer.Exit(code=0)
        latest = str(resp.json()["info"]["version"])
    except (requests.RequestException, KeyError, ValueError):
        typer.secho("Unable to check for updates. Please check your network connection.", err=True)
        raise typer.Exit(code=0)

    from packaging.version import Version
    try:
        is_newer = Version(latest) > Version(__version__)
    except ValueError:
        is_newer = latest != __version__

    if not is_newer:
        typer.secho(f"✓ Already latest version ({__version__})", fg=typer.colors.GREEN)
        raise typer.Exit(code=0)

    typer.secho(f"New version available: {__version__} → {latest}", fg=typer.colors.CYAN)

    if check_only:
        typer.secho(f"Current version: {__version__}")
        typer.secho(f"Latest version:  {latest}")
        typer.secho("Run 'dierdanao update' to upgrade.")
        raise typer.Exit(code=0)

    typer.secho("Upgrading...")
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--upgrade", "dierdanao"]
        )
    except subprocess.CalledProcessError as e:
        typer.secho(f"✗ Upgrade failed: pip install failed", err=True, fg=typer.colors.RED)
        typer.secho(f"  Error: {e}", err=True)
        typer.secho("  Please try: pip install --upgrade dierdanao", err=True)
        raise typer.Exit(code=1)
    except Exception as e:
        typer.secho(f"✗ Upgrade failed: {e}", err=True, fg=typer.colors.RED)
        raise typer.Exit(code=1)

    try:
        init(global_install=True, force=True)
    except SystemExit:
        typer.secho(
            "  Skill re-deploy failed. Python package upgraded, but SKILL.md may need manual re-deploy.",
            err=True, fg=typer.colors.YELLOW,
        )

    state = read_cache()
    state.current_version = latest
    state.latest_version = latest
    state.notified = False
    write_cache(state)

    typer.secho(f"\n✓ dierdanao upgraded to {latest}", fg=typer.colors.GREEN)
    typer.secho("  Restart your AI agent to load new SKILL.md.", bold=True)


def _remove_all(dest_dir: Path) -> dict[str, str]:
    """Remove all deployed skills. Returns {skill_name: status}."""
    results = {}
    for skill_name in _get_skill_names():
        skill_path = dest_dir / skill_name
        if skill_path.exists():
            shutil.rmtree(skill_path)
            results[skill_name] = "removed"
        else:
            results[skill_name] = "not_found"

    tool_label = str(dest_dir)
    typer.secho(f"\n[{tool_label}]", fg=typer.colors.BLUE, bold=True)
    for skill_name, status in results.items():
        if status == "removed":
            typer.secho(f"  ✓ {skill_name}", fg=typer.colors.GREEN)
        else:
            typer.secho(f"  - {skill_name} (not found)", fg=typer.colors.YELLOW)
    return results


def _remove_data(level: str = "project"):
    """Remove memory data directories based on level: project, global, both, or empty for interactive."""
    valid = {"project", "global", "both", ""}
    if level not in valid:
        typer.secho(f"Unknown purge-data value: {level}. Use project, global, or both.", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)

    if level == "":
        project_dir = Path.cwd() / ".open-mem"
        global_dir = Path.home() / ".open-mem" / "data"

        has_project = project_dir.exists()
        has_global = global_dir.exists()

        if not has_project and not has_global:
            typer.secho("  No memory data directories found.", fg=typer.colors.YELLOW)
            return

        typer.secho("\nFound memory data directories:", bold=True)
        choices = []
        idx = 1
        if has_project:
            choices.append(("project", f"{project_dir} (project-level)"))
            idx += 1
        if has_global:
            choices.append(("global", f"{global_dir} (global)"))
            idx += 1
        if has_project and has_global:
            choices.append(("both", "Both"))

        for i, (key, desc) in enumerate(choices, 1):
            typer.secho(f"  {i}. {desc}")
        typer.secho(f"  0. Skip — keep all data")

        try:
            raw = input("\nChoose which to delete [0-{}]: ".format(len(choices)))
            selection = int(raw.strip())
        except (ValueError, EOFError):
            selection = 0

        if selection == 0:
            typer.secho("  Skipped data removal.", fg=typer.colors.YELLOW)
            return

        if 1 <= selection <= len(choices):
            chosen_key = choices[selection - 1][0]
            _remove_data(chosen_key)
        return

    if level in ("project", "both"):
        project_dir = Path.cwd() / ".open-mem"
        if project_dir.exists():
            shutil.rmtree(project_dir)
            typer.secho("  Memory data removed (.open-mem/)", fg=typer.colors.GREEN)
        else:
            typer.secho("  No .open-mem/ data found", fg=typer.colors.YELLOW)

    if level in ("global", "both"):
        global_dir = Path.home() / ".open-mem" / "data"
        if global_dir.exists():
            shutil.rmtree(global_dir)
            typer.secho("  Global data removed (~/.open-mem/data/)", fg=typer.colors.GREEN)
        else:
            typer.secho("  No ~/.open-mem/data/ found", fg=typer.colors.YELLOW)


if __name__ == "__main__":
    app()
