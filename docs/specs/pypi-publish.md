---
name: pypi-publish
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# PyPI 发布

核心定位：将 dierdanao 打包上传到 PyPI，建立标准的 Python 包分发渠道，为后续自动更新机制提供基础。

## 1. 项目概述

### 1.1 使命定义

dierdanao 当前通过 `pip install -e .` 本地可编辑模式安装，依赖 Gitee（备选 GitHub）git clone 分发。上传 PyPI 后：

- 用户可通过 `pip install dierdanao` 一键安装
- 自动更新可调用 `pip install --upgrade dierdanao`
- 版本管理标准化，通过 git tags + PyPI releases 同步

### 1.2 发布双轨策略

| 目标 | 仓库 | 用途 |
|------|------|------|
| TestPyPI | `test.pypi.org` | 每次发布前用 dev 版本验证构建和安装 |
| PyPI (正式) | `pypi.org` | 正式版本发布 |

### 1.3 版本区隔

TestPyPI 与正式 PyPI 使用 dev 版本号区分：

| 阶段 | 版本号示例 |
|------|-----------|
| TestPyPI（验证） | `1.1.0.dev1` |
| 正式 PyPI | `1.1.0` |

---

## 2. 核心功能规格

### 2.1 pyproject.toml 配置

#### PYPI-001: 作者信息

```toml
authors = [
    {name = "pjr0"},
]
```

#### PYPI-002: 许可证声明

```toml
license = {text = "MIT"}
```

#### PYPI-003: README 作为 long description

```toml
readme = "README.md"
```

路径相对于 `pyproject.toml` 所在的项目根目录，`README.md` 在根目录下，setuptools 会自动包含。

#### PYPI-004: 分类器

```toml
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
    "Operating System :: MacOS",
    "Topic :: Scientific/Engineering :: Artificial Intelligence",
]
```

#### PYPI-005: 关键词

```toml
keywords = ["memory-engine", "ai-agent", "knowledge-graph", "faiss", "second-brain"]
```

#### PYPI-006: 项目链接

```toml
[project.urls]
Homepage = "https://gitee.com/pjr0/dierdanao"
Source = "https://gitee.com/pjr0/dierdanao"
BugTracker = "https://gitee.com/pjr0/dierdanao/issues"
Documentation = "https://gitee.com/pjr0/dierdanao#readme"
GitHub = "https://github.com/pjr0/dierdanao"
```

#### PYPI-007: 现有配置保持不变

以下字段已在 `pyproject.toml` 中存在，不做修改：

- `name`、`version`、`description`、`requires-python`
- `dependencies`、`[project.scripts]`、`[tool.setuptools.packages.find]`
- `[tool.setuptools.package-data]` 已声明 `dierdanao = ["skills/**/*.md"]`，8 个 SKILL.md 需在构建后验证打包

### 2.2 版本管理

#### PYPI-008: 单一版本来源

- `src/dierdanao/__init__.py` 中 `__version__ = "1.0.0"` 是唯一版本来源
- `pyproject.toml` 中的 `version = "1.0.0"` 手动与其同步

#### PYPI-009: 版本号格式

采用 `X.Y.Z` 语义化版本格式：

- 正式版：`1.0.0` → `1.1.0` → `2.0.0`
- 预发布版：`1.1.0.dev1` → `1.1.0.dev2`

#### PYPI-010: git tag 同步

正式版本发布后必须打 git tag：

```bash
git tag v<version>
git push origin --tags
```

Tag 名称格式：`v` + 版本号（如 `v1.1.0`）。

### 2.3 发布流程

#### PYPI-011: 环境准备

```bash
pip install build twine
```

`~/.pypirc` 已由用户预先配置，需包含正式 PyPI 和 TestPyPI 的 API token。

#### PYPI-012: 构建前清理

```bash
rm -rf dist/ src/dierdanao.egg-info/
```

每次构建前必须清理，防止遗留文件混入新包。

#### PYPI-013: 构建命令

```bash
python -m build
```

构建产物为 `.tar.gz`（源码包）和 `.whl`（wheel 包），输出到 `dist/` 目录。

#### PYPI-014: 构建验证 - SKILL.md 打包

```bash
tar tzf dist/dierdanao-*.tar.gz | grep SKILL.md
```

输出必须包含全部 8 个 skill 的 SKILL.md 文件：

- `src/dierdanao/skills/contradiction-finder/SKILL.md`
- `src/dierdanao/skills/dierdanao/SKILL.md`
- `src/dierdanao/skills/gap-detector/SKILL.md`
- `src/dierdanao/skills/hypothesis-generator/SKILL.md`
- `src/dierdanao/skills/knowledge-linker/SKILL.md`
- `src/dierdanao/skills/knowledge-synthesis/SKILL.md`
- `src/dierdanao/skills/open-mem-doctor/SKILL.md`
- `src/dierdanao/skills/open-mem/SKILL.md`

#### PYPI-015: 上传到 TestPyPI（先）

```bash
# 临时改版本号为 dev 版本（如 1.1.0.dev1）
# 编辑 src/dierdanao/__init__.py 和 pyproject.toml

# 构建
rm -rf dist/ && python -m build

# 上传
twine upload --repository testpypi dist/*
```

#### PYPI-016: TestPyPI 安装验证

```bash
pip install --index-url https://test.pypi.org/simple/ dierdanao==<dev_version>
```

验证项：

1. `python -c "import dierdanao; print(dierdanao.__version__)"` — 输出正确版本号
2. `dierdanao --help` — 正常输出帮助信息，退出码 0
3. `open-mem --help` — 正常输出帮助信息，退出码 0
4. `open-mem-doctor --output json` — 正常执行（Embedding 服务不可达时返回非 healthy 但不崩溃）
5. `dierdanao list-skills` — 可列出内置 skill 名称（如有此命令；若无则跳过）

验证通过后，恢复 `__version__` 为正式版本号。

#### PYPI-017: 上传到正式 PyPI

```bash
# 确保版本号已恢复为正式版本
# 确保 dist/ 中只有本次构建产物

twine upload dist/*
```

#### PYPI-018: 发布后操作

```bash
# 打 git tag
git tag v<version> && git push origin --tags

# 清理构建产物
rm -rf dist/ src/dierdanao.egg-info/
```

---

## 3. 现有文件修改清单

| 文件 | 修改类型 | 说明 |
|------|---------|------|
| `pyproject.toml` | 新增字段 | 添加 PYPI-001 至 PYPI-006 的元数据字段 |
| `src/dierdanao/__init__.py` | 不变 | 保持为唯一版本来源 |

无需新增任何文件。

---

## 4. 与 AI Agent 自主安装的衔接

PyPI 发布后不影响现有的 `AI-INSTALL.md` + `install.sh` 安装流程。两者可共存：

| 安装方式 | 适用场景 |
|---------|---------|
| `pip install dierdanao` | 已有 PyPI 后，最简安装方式 |
| AI-INSTALL.md 流程 | AI Agent 自主安装，会 git clone + install.sh |
| `pip install -e .` | 开发调试 |

后续自动更新机制将在此基础上建设，核心路径为：

```
检查 PyPI 版本 → pip install --upgrade dierdanao → dierdanao init --force 重新部署 SKILL.md
```

---

## 5. 需求编号清单

| 编号 | 描述 |
|------|------|
| PYPI-001 | 作者信息 |
| PYPI-002 | 许可证声明 |
| PYPI-003 | README 作为 long description |
| PYPI-004 | 分类器 |
| PYPI-005 | 关键词 |
| PYPI-006 | 项目链接 |
| PYPI-007 | 现有配置保持不变 |
| PYPI-008 | 单一版本来源 |
| PYPI-009 | 版本号格式 |
| PYPI-010 | git tag 同步 |
| PYPI-011 | 环境准备 |
| PYPI-012 | 构建前清理 |
| PYPI-013 | 构建命令 |
| PYPI-014 | 构建验证 - SKILL.md 打包 |
| PYPI-015 | 上传到 TestPyPI（先） |
| PYPI-016 | TestPyPI 安装验证 |
| PYPI-017 | 上传到正式 PyPI |
| PYPI-018 | 发布后操作 |
