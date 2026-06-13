# PyPI 发布 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add PyPI metadata to `pyproject.toml` and execute the first release cycle (build → TestPyPI verify → PyPI publish → git tag).

**Architecture:** Setuptools-based packaging with `pyproject.toml` as single configuration file. No `setup.py` or `MANIFEST.in` needed. Two-stage release: TestPyPI with dev version, then official PyPI with release version.

**Tech Stack:** Python 3.10+, setuptools, build, twine, TestPyPI, PyPI, Git

---

### Task 1: Add PyPI metadata to pyproject.toml

**Files:**
- Modify: `pyproject.toml` — add metadata fields after `requires-python`

- [ ] **Step 1: Insert metadata fields into pyproject.toml**

Insert the following block after line 9 (`requires-python = ">=3.10"`) and before line 10 (`dependencies = [`):

```toml
authors = [
    {name = "pjr0"},
]
license = {text = "MIT"}
readme = "README.md"
keywords = ["memory-engine", "ai-agent", "knowledge-graph", "faiss", "second-brain"]
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Operating System :: POSIX :: Linux",
    "Operating System :: MacOS :: POSIX",
    "Topic :: Scientific/Engineering :: Artificial Intelligence",
]
```

- [ ] **Step 2: Add project URLs section**

Append these lines at the end of the file, after `python_files = ["test_*.py"]`:

```toml
[project.urls]
Homepage = "https://gitee.com/pjr0/dierdanao"
Source = "https://gitee.com/pjr0/dierdanao"
BugTracker = "https://gitee.com/pjr0/dierdanao/issues"
Documentation = "https://gitee.com/pjr0/dierdanao#readme"
```

- [ ] **Step 3: Verify the final pyproject.toml**

Run: `python3 -c "import tomllib; f=open('pyproject.toml','rb'); d=tomllib.load(f); print('OK:', d['project']['name'], d['project']['version'])"`

Expected output: `OK: dierdanao 1.0.0`

- [ ] **Step 4: Verify no existing tests break**

Run: `python3 -m pytest tests/ -x -q 2>&1 | tail -5`

Expected: all existing tests pass (no pre-existing failures).

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml
git commit -m "feat: add PyPI metadata to pyproject.toml

PYPI-001 authors, PYPI-002 license, PYPI-003 readme,
PYPI-004 classifiers, PYPI-005 keywords, PYPI-006 project.urls"
```

---

### Task 2: First release — build, TestPyPI, verify, PyPI, tag

**Dependencies:** Requires Task 1 complete (pyproject.toml has all metadata).

**Prerequisites:**
- `~/.pypirc` configured with both `pypi` and `testpypi` repositories and API tokens
- `build` and `twine` installed (`pip install build twine`)
- Git working tree clean

- [ ] **Step 1: Ensure build dependencies**

```bash
pip install build twine
```

- [ ] **Step 2: Clean old build artifacts**

```bash
rm -rf dist/ src/dierdanao.egg-info/
```

- [ ] **Step 3: Bump version to 1.1.0.dev1 and build**

Edit `src/dierdanao/__init__.py`:

```
__version__ = "1.1.0.dev1"
```

Edit `pyproject.toml` line 7:

```
version = "1.1.0.dev1"
```

Then build:

```bash
python -m build
```

Expected: `dist/dierdanao-1.1.0.dev1.tar.gz` and `dist/dierdanao-1.1.0.dev1-py3-none-any.whl` created.

- [ ] **Step 4: Verify SKILL.md files are in the tarball**

```bash
tar tzf dist/dierdanao-1.1.0.dev1.tar.gz | grep SKILL.md
```

Expected output (8 lines, order may vary):

```
dierdanao-1.1.0.dev1/src/dierdanao/skills/contradiction-finder/SKILL.md
dierdanao-1.1.0.dev1/src/dierdanao/skills/dierdanao/SKILL.md
dierdanao-1.1.0.dev1/src/dierdanao/skills/gap-detector/SKILL.md
dierdanao-1.1.0.dev1/src/dierdanao/skills/hypothesis-generator/SKILL.md
dierdanao-1.1.0.dev1/src/dierdanao/skills/knowledge-linker/SKILL.md
dierdanao-1.1.0.dev1/src/dierdanao/skills/knowledge-synthesis/SKILL.md
dierdanao-1.1.0.dev1/src/dierdanao/skills/open-mem-doctor/SKILL.md
dierdanao-1.1.0.dev1/src/dierdanao/skills/open-mem/SKILL.md
```

If any SKILL.md is missing, check `[tool.setuptools.package-data]` in `pyproject.toml`.

- [ ] **Step 5: Upload to TestPyPI**

```bash
twine upload --repository testpypi dist/*
```

Expected: exit code 0, output shows upload URL `https://test.pypi.org/project/dierdanao/1.1.0.dev1/`

- [ ] **Step 6: Install from TestPyPI and verify**

```bash
pip install --index-url https://test.pypi.org/simple/ dierdanao==1.1.0.dev1
```

Verify:

```bash
# 1) Version number correct
python -c "import dierdanao; print(dierdanao.__version__)"
# Expected: 1.1.0.dev1

# 2) CLI help works
dierdanao --help
# Expected: exits 0, prints help

# 3) Sub-commands available
open-mem --help
# Expected: exits 0

# 4) Doctor doesn't crash
open-mem-doctor --output json
# Expected: runs (may report unhealthy if no embedding service, but doesn't crash)
```

- [ ] **Step 7: Revert to release version, rebuild, upload to PyPI**

Edit `src/dierdanao/__init__.py`:

```
__version__ = "1.1.0"
```

Edit `pyproject.toml` line 7:

```
version = "1.1.0"
```

Clean rebuild:

```bash
rm -rf dist/ && python -m build
```

Verify version in dist filenames:

```bash
ls dist/
# Expected: dierdanao-1.1.0.tar.gz  dierdanao-1.1.0-py3-none-any.whl
```

Upload to PyPI:

```bash
twine upload dist/*
```

Expected: exit code 0, shows `https://pypi.org/project/dierdanao/1.1.0/`

- [ ] **Step 8: Tag the release**

```bash
git tag v1.1.0 && git push origin --tags
```

Expected: tag `v1.1.0` created and pushed to Gitee.

- [ ] **Step 9: Clean up build artifacts**

```bash
rm -rf dist/ src/dierdanao.egg-info/
```

- [ ] **Step 10: Verify published package from official PyPI**

In a clean environment (or temporary venv):

```bash
python3 -m venv /tmp/dierdanao-verify
source /tmp/dierdanao-verify/bin/activate
pip install dierdanao
dierdanao --help
open-mem --help
python -c "import dierdanao; print(dierdanao.__version__)"
# Expected: 1.1.0
deactivate
rm -rf /tmp/dierdanao-verify
```

- [ ] **Step 11: Final commit with version bump**

```bash
git add src/dierdanao/__init__.py pyproject.toml
git commit -m "chore: bump version to 1.1.0 for PyPI release"
```

---

## Spec Coverage

| Spec Requirement | Task | Verification |
|---|---|---|
| PYPI-001 authors | Task 1 Step 1 | pyproject.toml has `authors` block |
| PYPI-002 license | Task 1 Step 1 | pyproject.toml has `license = {text = "MIT"}` |
| PYPI-003 readme | Task 1 Step 1 | pyproject.toml has `readme = "README.md"` |
| PYPI-004 classifiers | Task 1 Step 1 | pyproject.toml has `classifiers` list |
| PYPI-005 keywords | Task 1 Step 1 | pyproject.toml has `keywords` list |
| PYPI-006 project.urls | Task 1 Step 2 | pyproject.toml has `[project.urls]` section |
| PYPI-007 existing config unchanged | Task 1 Step 3 | `dependencies`, `[project.scripts]`, `[tool.setuptools.*]` untouched |
| PYPI-008 single version source | Task 2 Step 3/7 | `__init__.py` is where version is changed |
| PYPI-009 version format semver | Task 2 | `.devN` for pre-release, `X.Y.Z` for release |
| PYPI-010 git tag | Task 2 Step 8 | `git tag v1.1.0` |
| PYPI-011 build dependencies | Task 2 Step 1 | `pip install build twine` |
| PYPI-012 clean before build | Task 2 Step 2 | `rm -rf dist/ src/dierdanao.egg-info/` |
| PYPI-013 build command | Task 2 Step 3 | `python -m build` |
| PYPI-014 verify SKILL.md in tarball | Task 2 Step 4 | `tar tzf ... | grep SKILL.md` |
| PYPI-015 upload to TestPyPI | Task 2 Step 5 | `twine upload --repository testpypi` |
| PYPI-016 TestPyPI install verification | Task 2 Step 6 | `pip install --index-url ...` |
| PYPI-017 upload to PyPI | Task 2 Step 7 | `twine upload dist/*` |
| PYPI-018 post-release (tag + cleanup) | Task 2 Step 8, 9 | tag + `rm -rf dist/` |
