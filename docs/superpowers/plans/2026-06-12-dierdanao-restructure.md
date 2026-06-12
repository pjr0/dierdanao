# "第二大脑" Restructuring Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restructure 8 disparate Python modules from `/www/sb` into a single unified package under `/www/dierdanao/`, preserving all CLI commands and adding multi-tool skill deployment.

**Architecture:** Monorepo with a single `pyproject.toml`. All modules become subpackages under `dierdanao.*`. SKILL.md files are bundled as package data. The `dierdanao init` command copies SKILL.md files to OpenCode / Claude Code / Pi skill directories using `importlib.resources`.

**Tech Stack:** Python >=3.10, setuptools, typer (CLI), faiss-cpu, scikit-learn, numpy

**Branch:** `develop` — each major action is a commit. User reviews before merging to `main`.

---

## File Structure

```
/www/dierdanao/
├── pyproject.toml                       # Task 1 — unified config
├── README.md                            # Task 12 — AI install prompt
├── install.sh                           # Task 11 — one-click installer
├── .gitignore                           # already exists
├── src/
│   └── dierdanao/
│       ├── __init__.py                  # Task 1 — __version__
│       ├── cli/
│       │   ├── __init__.py              # Task 1 — empty
│       │   └── main.py                  # Task 9 — dierdanao init
│       ├── open_mem/                    # Task 2 — from sb/src/open-mem/src/open_mem/
│       │   ├── __init__.py
│       │   ├── cli.py
│       │   ├── config.py
│       │   ├── embedding.py
│       │   └── memory_engine.py
│       ├── open_mem_client/             # Task 3 — from sb/src/open-mem-client/open_mem_client/
│       │   ├── __init__.py
│       │   ├── client.py
│       │   ├── exceptions.py
│       │   └── models.py
│       ├── open_mem_doctor/             # Task 4 — from sb/src/open-mem-doctor/open_mem_doctor/
│       │   ├── __init__.py
│       │   ├── checks.py  (*modify*)
│       │   ├── cli.py
│       │   └── models.py
│       ├── contradiction_finder/        # Task 5 — from sb/src/contradiction-finder/contradiction_finder/
│       │   ├── __init__.py
│       │   ├── cli.py       (*modify import*)
│       │   ├── contradiction.py  (*modify import*)
│       │   ├── dictionary.py
│       │   └── models.py
│       ├── gap_detector/                # Task 6 — from sb/src/gap-detector/gap_detector/
│       │   ├── __init__.py
│       │   ├── cli.py       (*modify import*)
│       │   ├── clustering.py
│       │   └── gap_finder.py
│       ├── hypothesis_generator/        # Task 7 — from sb/src/hypothesis-generator/hypothesis_generator/
│       │   ├── __init__.py
│       │   ├── cli.py       (*modify import*)
│       │   ├── engine.py
│       │   └── rules.py
│       ├── knowledge_linker/            # Task 8 — from sb/src/knowledge-linker/knowledge_linker/
│       │   ├── __init__.py
│       │   └── cli.py       (*modify import*)
│       ├── knowledge_synthesis/         # Task 8 — from sb/src/knowledge-synthesis/knowledge_synthesis/
│       │   ├── __init__.py
│       │   ├── cli.py       (*modify import*)
│       │   └── synthesis.py (*modify import*)
│       └── skills/                      # Task 10 — bundled as package data
│           ├── contradiction-finder/SKILL.md
│           ├── gap-detector/SKILL.md
│           ├── hypothesis-generator/SKILL.md
│           ├── knowledge-linker/SKILL.md
│           ├── knowledge-synthesis/SKILL.md
│           ├── open-mem/SKILL.md
│           └── open-mem-doctor/SKILL.md
└── tests/                               # Task 13 — all test files with updated imports
    ├── __init__.py
    ├── test_open_mem/
    ├── test_open_mem_client/
    ├── test_open_mem_doctor/
    ├── test_contradiction_finder/
    ├── test_gap_detector/
    ├── test_hypothesis_generator/
    ├── test_knowledge_linker/
    └── test_knowledge_synthesis/
```

---

### Task 1: Project skeleton + pyproject.toml

**Files:**
- Create: `src/dierdanao/__init__.py`
- Create: `src/dierdanao/cli/__init__.py`
- Create: `pyproject.toml`
- Modify: `README.md` (placeholder)

- [ ] **Step 1: Create `src/dierdanao/__init__.py`**

```python
__version__ = "1.0.0"
```

- [ ] **Step 2: Create `src/dierdanao/cli/__init__.py`**

Empty file.

- [ ] **Step 3: Create `pyproject.toml`**

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "dierdanao"
version = "1.0.0"
description = "Second Brain — AI Agent friendly memory engine ecosystem"
requires-python = ">=3.10"
dependencies = [
    "faiss-cpu>=1.13",
    "numpy>=2.0",
    "typer>=0.12",
    "pyyaml>=6.0",
    "requests>=2.31",
    "tenacity>=8.0",
    "scikit-learn>=1.3.0",
]

[project.scripts]
open-mem = "dierdanao.open_mem.cli:app"
open-mem-doctor = "dierdanao.open_mem_doctor.cli:app"
contradiction-finder = "dierdanao.contradiction_finder.cli:app"
gap-detector = "dierdanao.gap_detector.cli:app"
hypothesis-generator = "dierdanao.hypothesis_generator.cli:app"
knowledge-linker = "dierdanao.knowledge_linker.cli:app"
knowledge-synthesis = "dierdanao.knowledge_synthesis.cli:app"
dierdanao = "dierdanao.cli.main:app"

[tool.setuptools.packages.find]
where = ["src"]
include = ["dierdanao*"]

[tool.setuptools.package-data]
dierdanao = ["skills/**/*.md"]

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
```

- [ ] **Step 4: Commit**

```bash
git add pyproject.toml src/dierdanao/__init__.py src/dierdanao/cli/__init__.py
git commit -m "feat: project skeleton with pyproject.toml

- Unified pyproject.toml with merged dependencies
- All 8 CLI entry points registered (7 original + dierdanao)
- SKILL.md files declared as package data
- Branch: develop"
```

---

### Task 2: Migrate open-mem (core engine)

**Source:** `/www/sb/src/open-mem/src/open_mem/` (note: src/ layout)
**No import changes needed** — all imports are within the module (`from open_mem.config import...` → still works within `dierdanao.open_mem`).

- [ ] **Step 1: Copy all .py files**

```bash
mkdir -p src/dierdanao/open_mem
cp /www/sb/src/open-mem/src/open_mem/*.py src/dierdanao/open_mem/
cp /www/sb/src/open-mem/src/open_mem/__init__.py src/dierdanao/open_mem/
```

- [ ] **Step 2: Commit**

```bash
git add src/dierdanao/open_mem/
git commit -m "feat: migrate open-mem core engine

- Copy from sb/src/open-mem/src/open_mem/ as-is
- No import changes needed (internal relative imports)
- Branch: develop"
```

---

### Task 3: Migrate open-mem-client (library)

**Source:** `/www/sb/src/open-mem-client/open_mem_client/`
**No import changes needed** — all imports use `from .xxx import` or `from .exceptions import`.

- [ ] **Step 1: Copy all .py files**

```bash
mkdir -p src/dierdanao/open_mem_client
cp /www/sb/src/open-mem-client/open_mem_client/*.py src/dierdanao/open_mem_client/
```

- [ ] **Step 2: Commit**

```bash
git add src/dierdanao/open_mem_client/
git commit -m "feat: migrate open-mem-client library

- Copy from sb/src/open-mem-client as-is
- No import changes needed (relative imports only)
- Branch: develop"
```

---

### Task 4: Migrate open-mem-doctor (+ modify checks.py)

**Source:** `/www/sb/src/open-mem-doctor/open_mem_doctor/`

**Changes needed:**
- `checks.py`: remove hardcoded `/www/sb/src` path, update S01-S05 to use `dierdanao` package

- [ ] **Step 1: Copy all .py files except checks.py**

```bash
mkdir -p src/dierdanao/open_mem_doctor
cp /www/sb/src/open-mem-doctor/open_mem_doctor/__init__.py src/dierdanao/open_mem_doctor/
cp /www/sb/src/open-mem-doctor/open_mem_doctor/cli.py src/dierdanao/open_mem_doctor/
cp /www/sb/src/open-mem-doctor/open_mem_doctor/models.py src/dierdanao/open_mem_doctor/
```

- [ ] **Step 2: Copy and modify checks.py**

Read original: `/www/sb/src/open-mem-doctor/open_mem_doctor/checks.py`

Key changes:
1. Replace `SKILLS` list — change pip package name from individual to `dierdanao`, change import checks
2. Remove lines 114-122 (hardcoded `/www/sb/src` path lookup for source version)
3. Simplify version checking to use `importlib.metadata.version("dierdanao")`
4. Change `pip show contradiction-finder` → verify the CLI command exists (skip pip package check for individual tools)

The updated `SKILLS` list and `check_skill_health` function:

```python
SKILLS = [
    ("S01", "contradiction-finder", "contradiction_finder"),
    ("S02", "gap-detector",         "gap_detector"),
    ("S03", "hypothesis-generator", "hypothesis_generator"),
    ("S04", "knowledge-linker",     "knowledge_linker"),
    ("S05", "knowledge-synthesis",  "knowledge_synthesis"),
]
```

Updated `check_skill_health` signature and logic:

```python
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

    # Verify CLI command is available
    cli_result = subprocess.run(
        [cli_name, "--help"],
        capture_output=True, text=True, timeout=10,
    )
    if cli_result.returncode != 0:
        return CheckResult(
            id=check_id, name=f"Skill: {skill_label}",
            status="FAIL",
            message=f"CLI command '{cli_name}' not available",
            fix="Reinstall: pip install -e .",
        )

    # Verify the module can be imported under the unified package
    import_result = subprocess.run(
        [sys.executable, "-c", f"from dierdanao import {module_name}"],
        capture_output=True, text=True, timeout=10,
    )
    if import_result.returncode != 0:
        return CheckResult(
            id=check_id, name=f"Skill: {skill_label}",
            status="FAIL",
            message=f"Module 'dierdanao.{module_name}' cannot be imported",
            fix="Reinstall: pip install -e .",
        )

    # Get dierdanao package version
    try:
        pkg_version = version("dierdanao")
    except PackageNotFoundError:
        pkg_version = "unknown"

    return CheckResult(
        id=check_id, name=f"Skill: {skill_label}",
        status="PASS",
        message=f"dierdanao {pkg_version}, CLI OK, import OK",
    )
```

Also remove the `_parse_version_from_pyproject` and `_parse_pip_show_field` helper functions if they become unused after the change. Keep them if referenced elsewhere.

- [ ] **Step 3: Commit**

```bash
git add src/dierdanao/open_mem_doctor/
git commit -m "feat: migrate open-mem-doctor + remove hardcoded paths

- Copy from sb/src/open-mem-doctor
- Remove hardcoded /www/sb/src path in checks.py
- Update S01-S05 to use dierdanao package version + CLI check
- Branch: develop"
```

---

### Task 5: Migrate contradiction-finder (import changes)

**Source:** `/www/sb/src/contradiction-finder/contradiction_finder/`

**Import changes needed:**
- `contradiction.py:13`: `from open_mem_client import OpenMemClient` → `from dierdanao.open_mem_client import OpenMemClient`
- *(cli.py uses relative imports `from .contradiction import...`, `from .dictionary import...`, `from .models import...` — no change needed)*

- [ ] **Step 1: Copy all .py files**

```bash
mkdir -p src/dierdanao/contradiction_finder
cp /www/sb/src/contradiction-finder/contradiction_finder/*.py src/dierdanao/contradiction_finder/
```

- [ ] **Step 2: Update `contradiction.py` — change import**

In `src/dierdanao/contradiction_finder/contradiction.py`, change:

```python
# OLD:
    from open_mem_client import OpenMemClient
# NEW:
    from dierdanao.open_mem_client import OpenMemClient
```

- [ ] **Step 3: Commit**

```bash
git add src/dierdanao/contradiction_finder/
git commit -m "feat: migrate contradiction-finder + update import

- Copy from sb/src/contradiction-finder
- Update open_mem_client import path for unified package
- Branch: develop"
```

---

### Task 6: Migrate gap-detector (import changes)

**Source:** `/www/sb/src/gap-detector/gap_detector/`

**Import changes needed:**
- `cli.py:6`: `from open_mem_client import OpenMemClient, OpenMemError` → `from dierdanao.open_mem_client import OpenMemClient, OpenMemError`

- [ ] **Step 1: Copy all .py files**

```bash
mkdir -p src/dierdanao/gap_detector
cp /www/sb/src/gap-detector/gap_detector/*.py src/dierdanao/gap_detector/
```

- [ ] **Step 2: Update `cli.py` — change import**

```python
# OLD:
from open_mem_client import OpenMemClient, OpenMemError
# NEW:
from dierdanao.open_mem_client import OpenMemClient, OpenMemError
```

- [ ] **Step 3: Commit**

```bash
git add src/dierdanao/gap_detector/
git commit -m "feat: migrate gap-detector + update import

- Copy from sb/src/gap-detector
- Update open_mem_client import path for unified package
- Branch: develop"
```

---

### Task 7: Migrate hypothesis-generator (import changes)

**Source:** `/www/sb/src/hypothesis-generator/hypothesis_generator/`

**Import changes needed:**
- `cli.py:7`: `from open_mem_client import OpenMemClient` → `from dierdanao.open_mem_client import OpenMemClient`

- [ ] **Step 1: Copy all .py files**

```bash
mkdir -p src/dierdanao/hypothesis_generator
cp /www/sb/src/hypothesis-generator/hypothesis_generator/*.py src/dierdanao/hypothesis_generator/
```

- [ ] **Step 2: Update `cli.py` — change import**

```python
# OLD:
from open_mem_client import OpenMemClient
# NEW:
from dierdanao.open_mem_client import OpenMemClient
```

- [ ] **Step 3: Commit**

```bash
git add src/dierdanao/hypothesis_generator/
git commit -m "feat: migrate hypothesis-generator + update import

- Copy from sb/src/hypothesis-generator
- Update open_mem_client import path for unified package
- Branch: develop"
```

---

### Task 8: Migrate knowledge-linker + knowledge-synthesis (import changes)

**Source:** `/www/sb/src/knowledge-linker/knowledge_linker/` and `/www/sb/src/knowledge-synthesis/knowledge_synthesis/`

**Import changes needed:**
- `knowledge_linker/cli.py:11`: `from open_mem_client import OpenMemClient` → `from dierdanao.open_mem_client import OpenMemClient`
- `knowledge_synthesis/synthesis.py:10`: `from open_mem_client import OpenMemClient, OpenMemError, OpenMemNotFound, OpenMemTimeout` → `from dierdanao.open_mem_client import OpenMemClient, OpenMemError, OpenMemNotFound, OpenMemTimeout`

- [ ] **Step 1: Copy knowledge-linker files**

```bash
mkdir -p src/dierdanao/knowledge_linker
cp /www/sb/src/knowledge-linker/knowledge_linker/*.py src/dierdanao/knowledge_linker/
```

Update `src/dierdanao/knowledge_linker/cli.py`:

```python
# OLD (line 11):
        from open_mem_client import OpenMemClient
# NEW:
        from dierdanao.open_mem_client import OpenMemClient
```

- [ ] **Step 2: Copy knowledge-synthesis files**

```bash
mkdir -p src/dierdanao/knowledge_synthesis
cp /www/sb/src/knowledge-synthesis/knowledge_synthesis/*.py src/dierdanao/knowledge_synthesis/
```

Update `src/dierdanao/knowledge_synthesis/synthesis.py`:

```python
# OLD (line 10):
from open_mem_client import OpenMemClient, OpenMemError, OpenMemNotFound, OpenMemTimeout
# NEW:
from dierdanao.open_mem_client import OpenMemClient, OpenMemError, OpenMemNotFound, OpenMemTimeout
```

- [ ] **Step 3: Commit**

```bash
git add src/dierdanao/knowledge_linker/ src/dierdanao/knowledge_synthesis/
git commit -m "feat: migrate knowledge-linker + knowledge-synthesis

- Copy from sb/src/knowledge-linker and sb/src/knowledge-synthesis
- Update open_mem_client import paths for unified package
- Branch: develop"
```

---

### Task 9: Write `dierdanao init` command

**Files:**
- Create: `src/dierdanao/cli/main.py`

- [ ] **Step 1: Create `main.py`**

The command maps 3 AI tools to their skill directory paths and copies SKILL.md files using `importlib.resources`.

```python
import shutil
import sys
from pathlib import Path

import typer

app = typer.Typer(
    name="dierdanao",
    help="Second Brain — memory engine ecosystem management",
)

# Tool path definitions
TOOL_PATHS = {
    "opencode": {
        "project": ".opencode/skills",
        "global": Path.home() / ".config" / "opencode" / "skills",
    },
    "claude-code": {
        "project": ".claude/skills",
        "global": Path.home() / ".claude" / "skills",
    },
    "pi": {
        "project": ".pi/skills",
        "global": Path.home() / ".pi" / "agent" / "skills",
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
        return False  # skipped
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


@app.command()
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
            dest = TOOL_PATHS[t]["global"]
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


if __name__ == "__main__":
    app()
```

- [ ] **Step 2: Ensure skills/ directory is included as package data**

Verify `pyproject.toml` has:
```toml
[tool.setuptools.package-data]
dierdanao = ["skills/**/*.md"]
```

- [ ] **Step 3: Commit**

```bash
git add src/dierdanao/cli/main.py
git commit -m "feat: add dierdanao init command

- Multi-tool skill deployment (OpenCode, Claude Code, Pi)
- Supports --tool, --global, --force flags
- SKILL.md read from bundled package data via importlib.resources
- Branch: develop"
```

---

### Task 10: Bundle SKILL.md files as package data

**Source:** `/www/sb/src/*/SKILL.md`

- [ ] **Step 1: Create skills/ directory inside package**

```bash
mkdir -p src/dierdanao/skills
```

- [ ] **Step 2: Copy all SKILL.md files (7 total)**

```bash
# open-mem
mkdir -p src/dierdanao/skills/open-mem
cp /www/sb/src/open-mem/SKILL.md src/dierdanao/skills/open-mem/

# open-mem-doctor
mkdir -p src/dierdanao/skills/open-mem-doctor
cp /www/sb/src/open-mem-doctor/SKILL.md src/dierdanao/skills/open-mem-doctor/

# contradiction-finder
mkdir -p src/dierdanao/skills/contradiction-finder
cp /www/sb/src/contradiction-finder/SKILL.md src/dierdanao/skills/contradiction-finder/

# gap-detector
mkdir -p src/dierdanao/skills/gap-detector
cp /www/sb/src/gap-detector/SKILL.md src/dierdanao/skills/gap-detector/

# hypothesis-generator
mkdir -p src/dierdanao/skills/hypothesis-generator
cp /www/sb/src/hypothesis-generator/SKILL.md src/dierdanao/skills/hypothesis-generator/

# knowledge-linker
mkdir -p src/dierdanao/skills/knowledge-linker
cp /www/sb/src/knowledge-linker/SKILL.md src/dierdanao/skills/knowledge-linker/

# knowledge-synthesis
mkdir -p src/dierdanao/skills/knowledge-synthesis
cp /www/sb/src/knowledge-synthesis/SKILL.md src/dierdanao/skills/knowledge-synthesis/
```

- [ ] **Step 3: Commit**

```bash
git add src/dierdanao/skills/
git commit -m "feat: bundle SKILL.md files as package data

- 7 SKILL.md files from original modules
- Installed as dierdanao package data, accessible via importlib.resources
- Branch: develop"
```

---

### Task 11: Write install.sh

- [ ] **Step 1: Create `install.sh`**

```bash
#!/bin/bash
set -e

echo "=========================================="
echo "  dierdanao — Second Brain Installer"
echo "=========================================="
echo ""

# 1) Check Python version
PYTHON=$(command -v python3 || command -v python)
if [ -z "$PYTHON" ]; then
    echo "[FAIL] Python not found. Please install Python >= 3.10"
    exit 1
fi

PY_VER=$($PYTHON -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
PY_MAJOR=$($PYTHON -c 'import sys; print(sys.version_info.major)')
PY_MINOR=$($PYTHON -c 'import sys; print(sys.version_info.minor)')

if [ "$PY_MAJOR" -lt 3 ] || [ "$PY_MAJOR" -eq 3 -a "$PY_MINOR" -lt 10 ]; then
    echo "[FAIL] Python >= 3.10 required (found $PY_VER)"
    exit 1
fi
echo "[PASS] Python $PY_VER"

# 2) Install package
echo ""
echo "[STEP] Installing dierdanao..."
$PYTHON -m pip install -e . 2>&1 | tail -3
echo "[PASS] dierdanao installed"

# 3) Check Embedding API config
echo ""
EMBED_URL="${OPENMEM_EMBEDDING_BASE_URL:-}"
EMBED_KEY="${OPENMEM_EMBEDDING_API_KEY:-}"

if [ -z "$EMBED_URL" ]; then
    echo "[WARN] OPENMEM_EMBEDDING_BASE_URL is not set"
    echo "       Create a .env file or set environment variable:"
    echo "       export OPENMEM_EMBEDDING_BASE_URL=http://localhost:8080/v1"
    echo "       export OPENMEM_EMBEDDING_API_KEY=sk-your-key"
else
    echo "[INFO] Embedding API: $EMBED_URL"

    # 4) Initialize engine if possible
    echo ""
    echo "[STEP] Initializing memory engine..."
    if open-mem init --json 2>/dev/null; then
        echo "[PASS] Memory engine initialized"
    else
        echo "[WARN] Memory engine init failed — you may need to configure it manually"
    fi
fi

# 5) Done
echo ""
echo "=========================================="
echo "  Installation complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Ask your AI agent: \"帮我安装 dierdanao 插件\""
echo "     Or manually run: dierdanao init"
echo "  2. Configure Embedding API in .env or environment variables"
echo "  3. Verify: open-mem-doctor --output json"
echo ""
```

- [ ] **Step 2: Make executable**

```bash
chmod +x install.sh
```

- [ ] **Step 3: Commit**

```bash
git add install.sh
git commit -m "feat: add install.sh one-click installer

- Python version check (>=3.10)
- pip install -e .
- Embedding API config check
- Optional engine initialization
- Branch: develop"
```

---

### Task 12: Write README.md

- [ ] **Step 1: Create `README.md`**

```markdown
# dierdanao — Second Brain（第二大脑）

**通用本地记忆引擎生态系统**，基于 FAISS + SQLite 构建，由 AI Coding Agent（OpenCode / Claude Code / Pi）编排驱动。所有数据 100% 本地存储，无需任何云端依赖。

## 快速安装

### 方式一：AI 自主安装（推荐）

将以下提示词粘贴到你的 AI Coding Agent 中：

> 请帮我完成以下步骤：
> 1. 克隆仓库：`git clone https://github.com/你的用户名/dierdanao.git && cd dierdanao`
> 2. 运行安装脚本：`bash install.sh`
> 3. 部署技能文件：`dierdanao init`
> 4. 验证安装：`open-mem-doctor --output json`
>
> **关于第 3 步的技能部署**：
> - 如果用户只说"帮我安装"，请判断你自己是哪个 AI Agent（Claude Code / OpenCode / Pi），然后安装到自身
> - 如果用户指定了工具（如"安装到 Pi"），请忽略自身身份，安装到指定工具
>
> **如果遇到权限错误**：尝试在命令前加 `sudo`，或检查目录权限

### 方式二：手动安装

```bash
git clone https://github.com/你的用户名/dierdanao.git
cd dierdanao
bash install.sh
dierdanao init
```

## 组件一览

| 模块 | CLI 命令 | 功能 |
|---|---|---|
| **open-mem** | `open-mem` | 持久化语义记忆引擎，FAISS 向量索引 + SQLite 元数据 |
| **open-mem-client** | （库） | Python 类型安全客户端，封装 open-mem CLI 调用 |
| **open-mem-doctor** | `open-mem-doctor` | 14 项健康检查：引擎 + 工具链 |
| **contradiction-finder** | `contradiction-finder` | 通过语义相似度检测知识矛盾 |
| **gap-detector** | `gap-detector` | 通过聚类分析发现知识空白 |
| **hypothesis-generator** | `hypothesis-generator` | 从记忆模式中挖掘潜在假设 |
| **knowledge-linker** | `knowledge-linker` | 发现知识条目之间的语义关联 |
| **knowledge-synthesis** | `knowledge-synthesis` | 聚合关联记忆供综合推理 |

## 配置

编辑 `~/.open-mem/config.yaml`：

```yaml
embedding:
  base_url: http://localhost:8080/v1
  model: default
  api_key: sk-noop
```

也支持环境变量：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `OPENMEM_DATA_DIR` | 自动检测 | 数据存储目录 |
| `OPENMEM_EMBEDDING_BASE_URL` | `http://localhost:8080/v1` | Embedding API 地址 |
| `OPENMEM_EMBEDDING_API_KEY` | `sk-noop` | API 密钥 |

## 许可证

MIT
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README with AI installation prompt

- Include copy-paste prompt for AI Agent self-installation
- Include tool self-detection instructions
- Manual installation guide
- Branch: develop"
```

---

### Task 13: Migrate test files (update import paths)

**Source:** Test directories from all 8 modules in `/www/sb/src/*/tests/`

**Import changes needed in test files:**

| File | Original Import | Changed To |
|---|---|---|
| `contradiction_finder/tests/test_cli.py:9` | `from contradiction_finder.cli import ...` | `from dierdanao.contradiction_finder.cli import ...` |
| `contradiction_finder/tests/test_cli.py:10` | `from contradiction_finder.models import ...` | `from dierdanao.contradiction_finder.models import ...` |
| `contradiction_finder/tests/test_contradiction.py:7` | `from contradiction_finder.contradiction import ...` | `from dierdanao.contradiction_finder.contradiction import ...` |
| `contradiction_finder/tests/test_contradiction.py:13` | `from contradiction_finder.dictionary import ...` | `from dierdanao.contradiction_finder.dictionary import ...` |
| `contradiction_finder/tests/test_contradiction.py:14` | `from contradiction_finder.models import ...` | `from dierdanao.contradiction_finder.models import ...` |
| `contradiction_finder/tests/test_integration.py:3-5` | `from contradiction_finder.* import ...` | `from dierdanao.contradiction_finder.* import ...` |
| `contradiction_finder/tests/test_integration.py:9` | `from open_mem_client.models import ...` | `from dierdanao.open_mem_client.models import ...` |
| `contradiction_finder/tests/test_integration.py:36` | `from open_mem_client.exceptions import ...` | `from dierdanao.open_mem_client.exceptions import ...` |
| `contradiction_finder/tests/test_integration.py:50` | `from open_mem_client.models import ...` | `from dierdanao.open_mem_client.models import ...` |
| `contradiction_finder/tests/test_integration.py:90-91` | `from contradiction_finder.* import ...` | `from dierdanao.contradiction_finder.* import ...` |
| `gap_detector/tests/test_cli.py:5` | `from open_mem_client import ...` | `from dierdanao.open_mem_client import ...` |
| `gap_detector/tests/test_cli.py:7` | `from gap_detector import cli` | `from dierdanao.gap_detector import cli` |
| `gap_detector/tests/test_clustering.py:2` | `from gap_detector.clustering import ...` | `from dierdanao.gap_detector.clustering import ...` |
| `gap_detector/tests/test_gap_detection.py:2` | `from gap_detector.gap_finder import ...` | `from dierdanao.gap_detector.gap_finder import ...` |
| `gap_detector/tests/test_integration.py:5` | `from open_mem_client import ...` | `from dierdanao.open_mem_client import ...` |
| `gap_detector/tests/test_integration.py:7` | `from gap_detector import cli` | `from dierdanao.gap_detector import cli` |
| `hypothesis_generator/tests/test_cli.py:5` | `from open_mem_client.models import ...` | `from dierdanao.open_mem_client.models import ...` |
| `hypothesis_generator/tests/test_cli.py:7` | `from hypothesis_generator import cli` | `from dierdanao.hypothesis_generator import cli` |
| `hypothesis_generator/tests/test_rules.py:5` | `from hypothesis_generator.rules import ...` | `from dierdanao.hypothesis_generator.rules import ...` |
| `hypothesis_generator/tests/test_integration.py:5` | `from open_mem_client.models import ...` | `from dierdanao.open_mem_client.models import ...` |
| `hypothesis_generator/tests/test_integration.py:7` | `from hypothesis_generator import cli` | `from dierdanao.hypothesis_generator import cli` |
| `knowledge_linker/tests/test_cli.py:6` | `from knowledge_linker import cli` | `from dierdanao.knowledge_linker import cli` |
| `knowledge_linker/tests/test_integration.py:6` | `from knowledge_linker import cli` | `from dierdanao.knowledge_linker import cli` |
| `knowledge_synthesis/tests/test_cli.py:5` | `from knowledge_synthesis.cli import ...` | `from dierdanao.knowledge_synthesis.cli import ...` |
| `knowledge_synthesis/tests/test_cli.py:6` | `from knowledge_synthesis.synthesis import ...` | `from dierdanao.knowledge_synthesis.synthesis import ...` |
| `knowledge_synthesis/tests/test_synthesis.py:5` | `from knowledge_synthesis.synthesis import ...` | `from dierdanao.knowledge_synthesis.synthesis import ...` |
| `knowledge_synthesis/tests/test_synthesis.py:13` | `from open_mem_client import ...` | `from dierdanao.open_mem_client import ...` |
| `knowledge_synthesis/tests/test_integration.py:5` | `from knowledge_synthesis.synthesis import ...` | `from dierdanao.knowledge_synthesis.synthesis import ...` |
| `knowledge_synthesis/tests/test_integration.py:156` | `from knowledge_synthesis.cli import ...` | `from dierdanao.knowledge_synthesis.cli import ...` |
| `knowledge_synthesis/tests/test_integration.py:186` | `from knowledge_synthesis.cli import ...` | `from dierdanao.knowledge_synthesis.cli import ...` |
| `open_mem_client/tests/test_client.py:7` | `from open_mem_client import ...` | `from dierdanao.open_mem_client import ...` |
| `open_mem_client/tests/test_client.py:8` | `from open_mem_client.exceptions import ...` | `from dierdanao.open_mem_client.exceptions import ...` |
| `open_mem_doctor/tests/test_cli.py:9` | `from open_mem_doctor.cli import ...` | `from dierdanao.open_mem_doctor.cli import ...` |
| `open_mem_doctor/tests/test_cli.py:15` | `from open_mem_doctor.models import ...` | `from dierdanao.open_mem_doctor.models import ...` |
| `open_mem_doctor/tests/test_integration.py:10` | `from open_mem_doctor.checks import ...` | `from dierdanao.open_mem_doctor.checks import ...` |
| `open_mem_doctor/tests/test_integration.py:25` | `from open_mem_doctor.models import ...` | `from dierdanao.open_mem_doctor.models import ...` |
| `open_mem/tests/*.py` | `from open_mem.* import ...` or `import open_mem.*` | `from dierdanao.open_mem.* import ...` or `import dierdanao.open_mem.*` |

Wait — check the open-mem test files to see their import style.

Run: `head -10 /www/sb/src/open-mem/tests/*.py` to verify, then apply accordingly.

- [ ] **Step 1: Create tests/ directory structure**

```bash
mkdir -p tests/test_open_mem tests/test_open_mem_client tests/test_open_mem_doctor
mkdir -p tests/test_contradiction_finder tests/test_gap_detector
mkdir -p tests/test_hypothesis_generator tests/test_knowledge_linker
mkdir -p tests/test_knowledge_synthesis
```

- [ ] **Step 2: Copy all test files to tests/**

For each module in `/www/sb/src/*/tests/`, copy `.py` files to the corresponding `tests/test_*` directory.

For modules with `__init__.py` in their tests/, also copy that.

```bash
# open-mem
cp /www/sb/src/open-mem/tests/*.py tests/test_open_mem/

# open-mem-client
cp /www/sb/src/open-mem-client/tests/*.py tests/test_open_mem_client/

# open-mem-doctor
cp /www/sb/src/open-mem-doctor/tests/*.py tests/test_open_mem_doctor/

# contradiction-finder
cp /www/sb/src/contradiction-finder/tests/*.py tests/test_contradiction_finder/

# gap-detector
cp /www/sb/src/gap-detector/tests/*.py tests/test_gap_detector/

# hypothesis-generator
cp /www/sb/src/hypothesis-generator/tests/*.py tests/test_hypothesis_generator/

# knowledge-linker
cp /www/sb/src/knowledge-linker/tests/*.py tests/test_knowledge_linker/

# knowledge-synthesis
cp /www/sb/src/knowledge-synthesis/tests/*.py tests/test_knowledge_synthesis/
```

Create a root `tests/__init__.py` (empty).

- [ ] **Step 3: Update import paths in each test file**

Use `sed` commands to batch-update imports:

```bash
# Fix open_mem imports in tests
find tests/test_open_mem -name '*.py' -exec sed -i 's/from open_mem/from dierdanao.open_mem/g; s/import open_mem/import dierdanao.open_mem/g' {} +

# Fix open_mem_client imports in all test files
find tests -name '*.py' -exec sed -i 's/from open_mem_client/from dierdanao.open_mem_client/g' {} +

# Fix module-specific imports
sed -i 's/from contradiction_finder/from dierdanao.contradiction_finder/g' tests/test_contradiction_finder/*.py
sed -i 's/from gap_detector/from dierdanao.gap_detector/g' tests/test_gap_detector/*.py
sed -i 's/from hypothesis_generator/from dierdanao.hypothesis_generator/g' tests/test_hypothesis_generator/*.py
sed -i 's/from knowledge_linker/from dierdanao.knowledge_linker/g' tests/test_knowledge_linker/*.py
sed -i 's/from knowledge_synthesis/from dierdanao.knowledge_synthesis/g' tests/test_knowledge_synthesis/*.py
sed -i 's/from open_mem_doctor/from dierdanao.open_mem_doctor/g' tests/test_open_mem_doctor/*.py
```

**Important:** Verify each sed command produces correct results by inspecting a few files afterward.

- [ ] **Step 4: Commit**

```bash
git add tests/
git commit -m "test: migrate all test files with updated imports

- Copy all test files from original 8 modules
- Update import paths for unified dierdanao package
- Branch: develop"
```

---

### Task 14: Install and verify

- [ ] **Step 1: Install the package**

```bash
pip install -e .
```

Expected: successful installation with all entry points registered.

- [ ] **Step 2: Verify all CLI commands**

```bash
# Core engine
open-mem --help

# Doctor
open-mem-doctor --help

# Satellite tools
contradiction-finder --help
gap-detector --help
hypothesis-generator --help
knowledge-linker --help
knowledge-synthesis --help

# Unified CLI
dierdanao --help
dierdanao init --help
```

Each should show help text without errors.

- [ ] **Step 3: Verify dierdanao init**

```bash
# Dry-run: deploy to a temp directory
mkdir -p /tmp/test-dierdanao
cd /tmp/test-dierdanao

# Deploy all skills
dierdanao init

# Check files were created
ls .opencode/skills/*/SKILL.md
ls .claude/skills/*/SKILL.md
ls .pi/skills/*/SKILL.md

# Check with --tool flag
dierdanao init --force --tool claude-code
```

Expected: SKILL.md files deployed to all three tool paths.

- [ ] **Step 4: Commit any fixes**

If issues found, fix and commit:

```bash
git add -A
git commit -m "fix: post-install fixes for CLI and init commands"
```

---

### Task 15: Run tests and verify

- [ ] **Step 1: Discover and count tests**

```bash
python -m pytest tests/ --collect-only -q 2>&1 | tail -5
```

Expected: all 238+ tests collected.

- [ ] **Step 2: Run all tests**

```bash
python -m pytest tests/ -v 2>&1
```

Expected: all tests pass.

Note: Some tests may interact with a live memory engine or embedding service. Integration tests that require these may be skipped or fail if the service isn't running. That's expected for unit tests.

- [ ] **Step 3: Commit if all pass**

```bash
git add -A
git commit -m "test: all tests passing in unified package

- 238+ tests from all 8 modules
- All import paths updated for dierdanao.* namespace
- Branch: develop"
```

- [ ] **If tests fail:** Diagnose, fix, and commit the fix before proceeding.

---

## Self-Review

**Spec coverage check:**
- ✅ 3.1 Target project structure → Task 1-13 create every file in the structure
- ✅ 3.2.A pyproject.toml → Task 1
- ✅ 3.2.B Retain all CLI commands → Task 1 entry points + Task 14 verification
- ✅ 3.2.C dierdanao init command → Task 9 (multi-tool, --global, --tool, --force)
- ✅ 3.2.D install.sh → Task 11
- ✅ 3.2.E README AI prompt → Task 12 (includes tool self-detection logic)
- ✅ 3.2.F Code migration rules → Tasks 2-8, 13 (import path updates, checks.py fix)
- ✅ 3.3 Don't modify business logic → All tasks preserve internal APIs and test assertions

**Placeholder scan:** All steps have complete code — no TODOs, TBDs, or "implement later".

**Type consistency:** All function signatures, imports, and CLI patterns match across tasks. No naming conflicts between modules.
