---
name: dierdanao-uninstall
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# dierdanao uninstall

## 1. 项目概述

### 1.1 使命定义

dierdanao uninstall 是 `dierdanao init` 的逆操作。用于从 AI Coding Agent（OpenCode / Claude Code / Pi）的 skill 目录中移除已部署的 SKILL.md 文件，并提供可选的记忆数据清理能力。支持精细化控制：可按工具筛选、按作用域（项目级/全局级）卸载，以及一键完全移除。

### 1.2 核心目标

- **逆操作完整性**：精确还原 `dierdanao init` 的部署痕迹，不遗留文件
- **安全**：默认只删除 skill 文件，不触碰用户数据（除非指定 --purge-data）
- **可观测**：每项操作输出明确状态（已移除/不存在）
- **幂等**：多次执行不报错，目标目录不存在时正常退出

---

## 2. CLI 接口定义

### 2.1 命令

```bash
dierdanao uninstall [OPTIONS]
```

### 2.2 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--global` | flag | 从全局 skill 目录移除 | False |
| `--tool` | str | 目标工具：opencode, claude-code, pi | 全部工具 |
| `--purge-data` | flag | 同时删除当前项目 `.open-mem/` 记忆数据目录 | False |
| `--all` | flag | 完全移除：skill 移除 + 数据删除 + 输出 pip uninstall 提示 | False |

### 2.3 支持的工具路径

| 工具 | 项目级路径 | 全局路径 |
|------|-----------|---------|
| OpenCode | `.opencode/skills/<skill>/SKILL.md` | `~/.config/opencode/skills/<skill>/SKILL.md` |
| Claude Code | `.claude/skills/<skill>/SKILL.md` | `~/.claude/skills/<skill>/SKILL.md` |
| Pi | `.pi/skills/<skill>/SKILL.md` | `~/.pi/agent/skills/<skill>/SKILL.md` |

### 2.4 输出格式

#### 正常卸载

```
[.claude/skills]
  ✓ open-mem
  ✓ contradiction-finder
  ✓ gap-detector
  ...

[.opencode/skills]
  ✓ open-mem
  ✓ contradiction-finder
  ...

Done. Restart your AI agent to apply changes.
```

#### 目标不存在

```
[.claude/skills]
  - open-mem (not found)
  - contradiction-finder (not found)
  ...
```

#### --all 模式

```
[~/.claude/skills]
  ✓ open-mem
  ...
  ✓ Memory data removed

💡 Run 'pip uninstall dierdanao -y' to fully remove the package.
Done. Restart your AI agent to apply changes.
```

### 2.5 错误处理

- 如果 `--tool` 指定了未知工具名（不是 opencode / claude-code / pi），输出错误信息并退出码 1
- 如果 skill 目录不存在，跳过该 skill 并输出 `(not found)`，不报错
- 如果 `.open-mem/` 目录不存在且指定了 `--purge-data`，输出提示但不报错

---

## 3. 需求清单

### 3.1 基础卸载

- **UNINSTALL-001**: `dierdanao uninstall` 移除**所有工具**（opencode, claude-code, pi）项目级目录下的已部署 skill 目录（`<cwd>/.opencode/skills/<skill>/`、`<cwd>/.claude/skills/<skill>/`、`<cwd>/.pi/skills/<skill>/`）
- **UNINSTALL-002**: `--tool claude-code` 只移除指定工具的 skill，其他工具的 skill 不受影响
- **UNINSTALL-003**: `--global` 从全局路径（`~/.claude/skills/` 等）移除，而非项目级路径
- **UNINSTALL-004**: 目标目录不存在时不应报错，正常退出码 0

### 3.2 数据清理

- **UNINSTALL-005**: `--purge-data` 删除当前目录下的 `.open-mem/` 目录（含所有向量索引和 SQLite 数据）
- **UNINSTALL-006**: `--purge-data` 时如果 `.open-mem/` 不存在，不应报错
- **UNINSTALL-007**: `--all` 同时执行 skill 移除 + 数据删除 + 输出 `pip uninstall` 提示

### 3.3 错误处理

- **UNINSTALL-008**: 指定未知的 `--tool` 值时输出错误信息并退出码 1
- **UNINSTALL-009**: 卸载完成后输出 `"Done. Restart your AI agent to apply changes."` 提示
- **UNINSTALL-010**: 通过 `--all` 完全移除后输出 `pip uninstall` 命令提示

---

## 4. 测试要求

- 每个 UNINSTALL-NNN 需求至少对应一条测试
- 测试函数 docstring 首行引用对应需求编号
- 验证覆盖：

```bash
diff <(grep -o 'UNINSTALL-[0-9]\+' docs/specs/dierdanao-uninstall.md | sort) \
     <(grep -oP '"""\KUNINSTALL-[0-9]+(?=:)' tests/test_cli_uninstall.py | sort) \
     && echo "✓ Full coverage"
```

### 4.1 测试用例清单

| 编号 | 测试函数 | 覆盖内容 |
|------|---------|---------|
| UNINSTALL-001 | `test_uninstall_removes_all_skills` | 全工具全 skill 移除 |
| UNINSTALL-002 | `test_uninstall_tool_flag` | --tool 隔离性 |
| UNINSTALL-003 | `test_uninstall_global_flag` | 全局路径卸载 |
| UNINSTALL-004 | `test_uninstall_skip_missing` | 路径不存在容错 |
| UNINSTALL-005 | `test_uninstall_purge_data` | --purge-data 删除数据 |
| UNINSTALL-006 | `test_uninstall_purge_data_no_data` | --purge-data 无数据容错 |
| UNINSTALL-007 | `test_uninstall_all_flag` | --all 完整性 |
| UNINSTALL-008 | `test_uninstall_unknown_tool` | 未知工具错误 |
| UNINSTALL-009 | `test_uninstall_shows_restart_message` | 完成提示 |
| UNINSTALL-010 | `test_uninstall_all_flag` | --all 含 pip 提示 |

---

## 5. 交付物清单

| 文件 | 说明 |
|------|------|
| `src/dierdanao/cli/main.py` | uninstall 命令实现（`_remove_all`, `_remove_data`） |
| `tests/test_cli_uninstall.py` | 完整测试套件（9 个测试，覆盖 10 条需求） |
| `docs/specs/dierdanao-uninstall.md` | 本文档 |
