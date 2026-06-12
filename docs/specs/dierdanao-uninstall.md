---
name: dierdanao-uninstall
version: 1.1.0
status: stable
last_updated: 2026-06-13
---

# dierdanao uninstall

核心定位：`dierdanao init` 的逆操作，从 AI Coding Agent（OpenCode / Claude Code / Pi）的 skill 目录中移除已部署的 SKILL.md 文件，并提供可选的记忆数据清理能力。

## 1. 项目概述

### 1.1 使命定义

dierdanao uninstall 是 dierdanao skill 部署管理工具的一部分（与 `init` 配套）。用于移除已部署到 AI Agent 工具目录下的 SKILL.md 文件。支持精细化控制：可按工具筛选、按作用域（项目级/全局级）卸载，以及一键完全移除。

### 1.2 核心目标

- **逆操作完整性**：精确还原 `dierdanao init` 的部署痕迹，不遗留文件
- **安全**：默认只删除 skill 文件，不触碰用户数据（除非指定 `--purge-data`）
- **数据目录感知**：open-mem 使用两级数据目录——项目级（`.open-mem/`）和用户级全局（`~/.open-mem/data/`），卸载时需让用户明确选择清理层级
- **幂等**：多次执行不报错，目标目录不存在时正常退出

### 1.3 数据目录两级结构

| 层级 | 路径 | 说明 |
|------|------|------|
| 项目级 | `<project>/.open-mem/` | 项目目录下，open-mem 自动检测并优先使用 |
| 用户级全局 | `~/.open-mem/data/` | 全局回退，项目级不存在时使用 |

### 1.4 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 编程语言 | Python 3.10+ | 与 open-mem 一致 |
| CLI 框架 | typer | 轻量、AI 友好 |
| 文件操作 | shutil + pathlib | 目录删除、文件清理 |
| 技能路径 | importlib.resources | 读取 SKILL.md 包数据获取技能列表 |
| LLM 调用 | 无 | 纯本地文件操作 |

---

## 2. 核心功能规格

### 2.1 工作流程

1. 确定目标范围：`--global` 切换到全局路径，`--tool` 筛选特定工具，默认全部工具 + 项目级路径
2. 遍历内部技能列表（通过 `importlib.resources` 从 `skills/` 目录获取）
3. 对每个技能名称，删除目标工具路径下对应的 `<skill>/` 目录
4. 如果目标目录不存在，跳过该技能并输出 `(not found)` 状态
5. 如果是 `--purge-data` 或 `--all`，进入数据清理流程：
   - **交互模式**（`--purge-data` 无值）：列出两级数据目录，提示用户选择
   - **非交互模式**（`--purge-data project|global|both`）：直接按指定层级删除
6. 如果是 `--all`，额外输出 `pip uninstall` 命令提示
7. 输出每项操作结果

### 2.2 数据清理选项

| 选项 | 说明 |
|------|------|
| `project` | 仅删除项目级 `.open-mem/` |
| `global` | 仅删除用户级 `~/.open-mem/data/` |
| `both` | 同时删除项目级和用户级数据 |
| 无值（交互） | CLI 列出选项，用户手动选择 |

### 2.3 支持的工具路径

| 工具 | 项目级路径 | 全局路径 |
|------|-----------|---------|
| OpenCode | `.opencode/skills/<skill>/SKILL.md` | `~/.config/opencode/skills/<skill>/SKILL.md` |
| Claude Code | `.claude/skills/<skill>/SKILL.md` | `~/.claude/skills/<skill>/SKILL.md` |
| Pi | `.pi/skills/<skill>/SKILL.md` | `~/.pi/agent/skills/<skill>/SKILL.md` |

---

## 3. CLI 接口定义

### 3.1 命令

```bash
dierdanao uninstall [OPTIONS]
```

### 3.2 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--global` | flag | 从全局 skill 目录移除 | False |
| `--tool` | str | 目标工具：opencode, claude-code, pi | 全部工具 |
| `--purge-data` | Optional[str] | 删除记忆数据：不加值进入交互模式；可选值：project, global, both | (不删除) |
| `--all` | flag | 完全移除：skill 移除 + 交互式数据清理 + 输出 pip uninstall 提示 | False |

### 3.3 输出格式

#### 正常卸载

```
[.claude/skills]
  open-mem
  contradiction-finder
  gap-detector

[.opencode/skills]
  open-mem
  contradiction-finder

Done. Restart your AI agent to apply changes.
```

#### 交互式数据清理（`--purge-data` 无值 或 `--all`）

```
[.claude/skills]
  open-mem
  ...

Found memory data directories:
  1. .open-mem/ (project-level)
  2. ~/.open-mem/data/ (global)
  3. Both
  0. Skip — keep all data

Choose which to delete [0-3]:
```

#### 非交互式（`--purge-data both`）

```
  Memory data removed (.open-mem/)
  Global data removed (~/.open-mem/data/)
```

#### 目标不存在

```
[.claude/skills]
  open-mem (not found)
  contradiction-finder (not found)
```

#### --all 模式完整输出

```
[~/.claude/skills]
  open-mem
  ...
  Memory data removed (.open-mem/)
  Global data removed (~/.open-mem/data/)

Run 'pip uninstall dierdanao -y' to fully remove the package.
Done. Restart your AI agent to apply changes.
```

### 3.4 错误处理

- 如果 `--tool` 指定了未知工具名（不是 opencode / claude-code / pi），输出错误信息并退出码 1
- 如果 skill 目录不存在，跳过并输出 `(not found)`，不报错
- 如果指定的数据目录不存在，输出提示但不报错
- `--purge-data` 指定了非法值（非 project/global/both），输出错误信息

---

## 4. 配置与环境变量

无需配置或环境变量。数据目录路径使用 `.open-mem/` 和 `~/.open-mem/data/`，参照 open-mem 的目录定义。

---

## 5. AI Agent 分析指引

### 5.1 Skill 命令映射

- 从所有工具移除: `command("dierdanao uninstall")`
- 从指定工具移除: `command("dierdanao uninstall --tool claude-code")`
- 移除技能 + 删除项目级数据: `command("dierdanao uninstall --purge-data project")`
- 移除技能 + 删除全部数据: `command("dierdanao uninstall --purge-data both")`
- 完全移除（交互式）: `command("dierdanao uninstall --all")`

### 5.2 分析步骤

1. **确认意图**：用户说"卸载插件"时，先确认是否要保留记忆数据。记忆数据可能存在于两处——项目级（`.open-mem/`）和用户级全局（`~/.open-mem/data/`）
2. **询问数据清理范围**：如果用户要删除数据，明确询问删除哪一层级的：
   - 只删项目级？用 `--purge-data project`
   - 只删全局？用 `--purge-data global`
   - 全部删除？用 `--purge-data both`
   - 不确定？列出两个位置让用户选择
3. **执行卸载**：按用户确认的范围执行 uninstall
4. **验证**：卸载完成后建议运行 `open-mem-doctor --output json` 检查其余模块是否正常
5. **不调用任何外部 API**

### 5.3 示例对话

用户："帮我卸载 dierdanao，数据也删掉"

- AI："记忆数据可能存在于两个位置：
  1. 项目级 `.open-mem/` —— 当前项目的数据
  2. 全局 `~/.open-mem/data/` —— 所有项目共享的数据
  
  你想删除哪些？"
- 用户："都删"
- AI 执行 `dierdanao uninstall --purge-data both`
- 回复："已卸载全部 skill，同时清除了项目级和全局记忆数据。运行 `open-mem-doctor` 验证系统中已无健康检查项。"

---

## 6. 需求清单

### 6.1 基础卸载

- **UNINSTALL-001**: `dierdanao uninstall` 移除所有工具（opencode, claude-code, pi）项目级目录下的已部署 skill 目录
- **UNINSTALL-002**: `--tool claude-code` 只移除指定工具的 skill，其他工具的 skill 不受影响
- **UNINSTALL-003**: `--global` 从全局路径移除，而非项目级路径
- **UNINSTALL-004**: 目标目录不存在时不应报错，正常退出码 0

### 6.2 数据清理

- **UNINSTALL-005**: `--purge-data` 无值进入交互模式，列出 `.open-mem/` 和 `~/.open-mem/data/` 让用户选择
- **UNINSTALL-006**: `--purge-data project` 删除项目级 `.open-mem/`，不存在时不报错
- **UNINSTALL-007**: `--purge-data global` 删除用户级 `~/.open-mem/data/`，不存在时不报错
- **UNINSTALL-008**: `--purge-data both` 同时删除项目级和用户级数据
- **UNINSTALL-009**: `--all` 执行 skill 移除 + 交互式数据清理 + 输出 `pip uninstall` 提示

### 6.3 错误处理

- **UNINSTALL-010**: 指定未知的 `--tool` 值时输出错误信息并退出码 1
- **UNINSTALL-011**: 卸载完成后输出 `"Done. Restart your AI agent to apply changes."` 提示
- **UNINSTALL-012**: 通过 `--all` 完全移除后输出 `pip uninstall` 命令提示

---

## 7. 测试要求

### 7.1 单元测试

| 测试模块 | 测试内容 | 覆盖率要求 |
|---------|---------|-----------|
| `test_uninstall.py` | 所有 CLI 参数、输出格式、错误处理、数据清理层级、边界场景 | 100% |

### 7.2 测试用例

| 编号 | 测试函数 | 覆盖内容 |
|------|---------|---------|
| UNINSTALL-001 | `test_uninstall_removes_all_skills` | 全工具全 skill 移除 |
| UNINSTALL-002 | `test_uninstall_tool_flag` | --tool 隔离性 |
| UNINSTALL-003 | `test_uninstall_global_flag` | 全局路径卸载 |
| UNINSTALL-004 | `test_uninstall_skip_missing` | 路径不存在容错 |
| UNINSTALL-005 | `test_uninstall_purge_data_interactive` | --purge-data 交互模式 |
| UNINSTALL-006 | `test_uninstall_purge_data_project` | --purge-data project |
| UNINSTALL-007 | `test_uninstall_purge_data_global` | --purge-data global |
| UNINSTALL-008 | `test_uninstall_purge_data_both` | --purge-data both |
| UNINSTALL-009 | `test_uninstall_all_flag` | --all 完整性 |
| UNINSTALL-010 | `test_uninstall_unknown_tool` | 未知工具错误 |
| UNINSTALL-011 | `test_uninstall_shows_restart_message` | 完成提示 |
| UNINSTALL-012 | `test_uninstall_all_flag` | --all 含 pip 提示 |

---

## 8. 测试映射

| 编号 | 测试函数 |
|------|---------|
| UNINSTALL-001 | `test_uninstall_removes_all_skills` |
| UNINSTALL-002 | `test_uninstall_tool_flag` |
| UNINSTALL-003 | `test_uninstall_global_flag` |
| UNINSTALL-004 | `test_uninstall_skip_missing` |
| UNINSTALL-005 | `test_uninstall_purge_data_interactive` |
| UNINSTALL-006 | `test_uninstall_purge_data_project` |
| UNINSTALL-007 | `test_uninstall_purge_data_global` |
| UNINSTALL-008 | `test_uninstall_purge_data_both` |
| UNINSTALL-009 | `test_uninstall_all_flag` |
| UNINSTALL-010 | `test_uninstall_unknown_tool` |
| UNINSTALL-011 | `test_uninstall_shows_restart_message` |
| UNINSTALL-012 | `test_uninstall_all_flag` |

---

## 9. 交付物清单

| 文件 | 项目路径 | 说明 |
|------|---------|------|
| `main.py` | `src/dierdanao/cli/main.py` | uninstall 命令实现 |
| `SKILL.md` | `src/dierdanao/skills/dierdanao/SKILL.md` | AI Agent Skill 文件（含 init + uninstall） |
| `tests/` | `tests/test_dierdanao/` | 单元测试（test_uninstall.py） |

---

## 10. 验收标准

- `dierdanao uninstall` 正确移除所有工具的 skill 目录，退出码 0
- `--tool` 参数正确筛选，其他工具不受影响
- `--global` 从全局路径移除
- `--purge-data` 无值进入交互模式，正确列出两级数据目录
- `--purge-data project` 删除 `.open-mem/`
- `--purge-data global` 删除 `~/.open-mem/data/`
- `--purge-data both` 删除两处
- `--all` 交互式完整执行并输出 pip 提示
- 目标不存在时正常退出，不报错
- 未知工具时输出错误并退出码 1
- 所有测试通过
