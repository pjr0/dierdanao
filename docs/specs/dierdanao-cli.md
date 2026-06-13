---
name: dierdanao-cli
version: 2.0.0
status: draft
last_updated: 2026-06-13
---

# dierdanao CLI

核心定位：dierdanao CLI 管理工具集合，涵盖 skill 部署（init）、卸载（uninstall）、自动更新（update）等生命周期管理命令。对应 `src/dierdanao/cli/` 模块。

## 1. 项目概述

### 1.1 使命定义

dierdanao CLI 提供 dierdanao 系统的一站式生命周期管理，包括：

- **`init`**：部署 SKILL.md 到 AI Agent 工具目录
- **`uninstall`**：从 AI Agent 工具目录移除已部署的 SKILL.md，并提供可选的记忆数据清理能力
- **`update`**：检查 PyPI 新版本并自动升级（Python 包 + SKILL.md 一体化更新）

### 1.2 核心目标

- **skill 部署**（init）：将 SKILL.md 复制到 AI Agent 工具目录，支持按工具和作用域细粒度控制
- **逆操作完整性**（uninstall）：精确还原 `dierdanao init` 的部署痕迹，不遗留文件
- **安全**（uninstall）：默认只删除 skill 文件，不触碰用户数据（除非指定 `--purge-data`）
- **数据目录感知**（uninstall）：open-mem 使用两级数据目录——项目级（`.open-mem/`）和用户级全局（`~/.open-mem/data/`），卸载时需让用户明确选择清理层级
- **幂等**（uninstall）：多次执行不报错，目标目录不存在时正常退出
- **自动更新**（update）：检查 PyPI 新版本，自动升级 Python 包并重新部署 SKILL.md
- **无感检查**（update）：每次 CLI 调用时后台静默检查版本，24 小时节流，不阻塞当前命令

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
| 版本检查 | `importlib.metadata` + PyPI JSON API | 获取本地版本和远程最新版本 |
| 版本比较 | `packaging.version` | 遵循 PyPI 的版本比较规则（PEP 440） |
| pip 升级 | `subprocess` + `sys.executable` | 调用当前解释器的 pip 执行升级 |
| API 调用 | `requests` | 查询 PyPI JSON API（已有依赖） |
| 缓存 | JSON 文件（`~/.cache/dierdanao/`） | 存储版本检查状态，支持 24 小时节流 |
| 退出开关 | 环境变量 `DIERDANAO_NO_UPDATE_CHECK` | 用户可完全禁用自动版本检查 |
| LLM 调用 | 无 | 纯本地文件操作 |

---

## 2. 核心功能规格

### 2.1 uninstall 命令

#### 2.1.1 工作流程

1. 确定目标范围：`--global` 切换到全局路径，`--tool` 筛选特定工具，默认全部工具 + 项目级路径
2. 遍历内部技能列表（通过 `importlib.resources` 从 `skills/` 目录获取）
3. 对每个技能名称，删除目标工具路径下对应的 `<skill>/` 目录
4. 如果目标目录不存在，跳过该技能并输出 `(not found)` 状态
5. 如果是 `--purge-data` 或 `--all`，进入数据清理流程：
   - **交互模式**（`--purge-data` 无值）：列出两级数据目录，提示用户选择
   - **非交互模式**（`--purge-data project|global|both`）：直接按指定层级删除
6. 如果是 `--all`，额外输出 `pip uninstall` 命令提示
7. 输出每项操作结果

### 2.2 update 命令

#### 2.2.1 版本检查流程

```
用户运行 dierdanao（或 open-mem 等）CLI 命令
    │
    ▼
┌─────────────────────────────────────────────────┐
│ 1. 检查环境变量 DIERDANAO_NO_UPDATE_CHECK       │
│    设置为 1 → 跳过                              │
└─────────────────────────────────────────────────┘
    │ 未设置 → 继续
    ▼
┌─────────────────────────────────────────────────┐
│ 2. 读取缓存 ~/.cache/dierdanao/update-state.json │
│    检查 last_check 是否超过 24 小时              │
│    不足 24 小时 → 跳过                          │
└─────────────────────────────────────────────────┘
    │ 已过期或无缓存 → 继续
    ▼
┌─────────────────────────────────────────────────┐
│ 3. 查询 PyPI JSON API                           │
│    GET https://pypi.org/pypi/dierdanao/json      │
│    提取 info.version 字段                       │
└─────────────────────────────────────────────────┘
    │ API 失败 → 静默跳过（不报错）
    │ 版本 <= 当前 → 更新缓存时间，跳过
    │ 版本 > 当前 → 继续
    ▼
┌─────────────────────────────────────────────────┐
│ 4. 写入缓存                                     │
│    latest_version = 远程版本                     │
│    notified = false                              │
│    当前命令执行完后，显示通知                      │
└─────────────────────────────────────────────────┘
```

#### 2.2.2 通知机制

- 版本检查在命令**启动时**执行，但通知在命令**执行完成**后输出
- 通知格式：`dierdanao X.Y.Z 可用（当前 A.B.C），运行 dierdanao update 升级`
- 通知输出到 stderr，不破坏 stdout 的结构化输出（如 `--json`）
- 缓存中 `notified=true` 时不重复通知
- 本地版本升级后（用户执行了 update），重置 `notified=false` 使新版本可通知

#### 2.2.3 升级流程（dierdanao update）

```
dierdanao update
    │
    ▼
1. 检查 PyPI 最新版本
   │  已是最新 → "✓ 已是最新版本 (X.Y.Z)" 退出码 0
   ▼
2. 确认升级信息
   显示：当前版本 → 目标版本
   自动继续（无需用户确认）
   ▼
3. pip install --upgrade dierdanao
   调用: subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "dierdanao"])
   │  失败 → 显示错误信息，退出码 1
   ▼
4. 重新部署 SKILL.md
   调用: deps://dierdanao init --force（内部调用，非子进程）
   │  失败 → 警告但不算整体失败
   ▼
5. 更新缓存
   current_version = 新版本
   latest_version = 新版本
   notified = false
   ▼
6. 报告结果
   "✓ dierdanao 已升级到 X.Y.Z"
   "  重新启动 AI Agent 以加载新的 SKILL.md"
```

### 2.3 数据清理选项（uninstall）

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
| `--purge-data` | Optional[str] | 删除记忆数据：可选值 project/global/both；传空字符串进入交互模式（见下方说明） | (不删除) |
| `--all` | flag | 完全移除：skill 移除 + 交互式数据清理 + 输出 pip uninstall 提示 | False |

> **关于 `--purge-data` 交互模式**：由于 Typer 框架限制，`--purge-data` 不接受"裸传参"（不加值的 flag 用法）。如需进入交互模式，须显式传入空字符串：`dierdanao uninstall --purge-data ""`。这在 shell 中等效于 `--purge-data ''`（单引号）或 `--purge-data` 后接空值。非交互模式用法不受影响：`--purge-data project`、`--purge-data global`、`--purge-data both` 均正常。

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

### 3.4 错误处理（uninstall）

- 如果 `--tool` 指定了未知工具名（不是 opencode / claude-code / pi），输出错误信息并退出码 1
- 如果 skill 目录不存在，跳过并输出 `(not found)`，不报错
- 如果指定的数据目录不存在，输出提示但不报错
- `--purge-data` 指定了非法值（非 project/global/both），输出错误信息

### 3.5 update 命令接口

```bash
dierdanao update [OPTIONS]
```

#### 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--yes`, `-y` | flag | 跳过确认提示，直接升级（预留，当前版本全自动无提示） | False |
| `--check-only` | flag | 仅检查版本，不执行升级 | False |

#### 输出格式

##### 已是最新

```
✓ 已是最新版本 (1.1.0)
```

##### 有更新 + 执行升级

```
发现新版本: 1.1.0 → 1.2.0
正在升级...
✓ dierdanao 已升级到 1.2.0
  重新启动 AI Agent 以加载新的 SKILL.md
```

##### 仅检查版本（--check-only）

```
当前版本: 1.1.0
最新版本: 1.2.0
可用更新: dierdanao update 升级
```

##### 无新版本（--check-only）

```
当前版本: 1.1.0
最新版本: 1.1.0
✓ 已是最新版本
```

##### 升级失败

```
✗ 升级失败: pip install 失败
  错误: [具体错误信息]
  请尝试手动运行: pip install --upgrade dierdanao
```

#### 错误处理

- PyPI API 不可达 → 输出 "无法检查更新，请检查网络连接"，退出码 0
- pip install 失败 → 输出错误信息，退出码 1（不影响已有安装）
- `dierdanao init --force` 失败 → 警告但不算整体失败（Python 包已升级），退出码 0

### 3.6 版本自动检查（hook）

通过 `typer` 的 `@app.callback()` 机制注入到每个 CLI 命令：

```python
@app.callback()
def main():
    """Second Brain — memory engine ecosystem management"""
    _check_update_background()  # 非阻塞版本检查
```

- callback 中发起异步 HTTP 请求查询 PyPI 最新版本
- 如果已有缓存且在 24 小时内，不发起请求
- 检查结果写入缓存文件，不阻塞命令执行
- 命令执行完成后，如果缓存中有待通知的新版本，输出通知到 stderr
- 通知仅当 `notified=false` 时输出一次，输出后设置 `notified=true`

适用命令范围：`dierdanao`、`dierdanao init`、`dierdanao uninstall`、`dierdanao update --check-only`

---

## 4. 配置与环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DIERDANAO_NO_UPDATE_CHECK` | 设为 `1` 时禁用自动版本检查 | (未设置) |
| `.open-mem/` | 数据目录路径 | 参照 open-mem 的目录定义 |
| `~/.open-mem/data/` | 全局数据目录路径 | 参照 open-mem 的目录定义 |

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

### 5.3 update 命令映射

- 检查更新: `command("dierdanao update --check-only")`
- 执行升级: `command("dierdanao update")`

### 5.4 自动更新分析步骤

1. **识别用户意图**：用户说"检查更新"、"升级"、"有没有新版本"时，对应 `dierdanao update --check-only`
2. **执行升级**：用户说"更新"、"升级到最新版"时，对应 `dierdanao update`
3. **验证**：升级完成后建议运行 `open-mem-doctor --output json` 确认系统健康
4. **版本回退**：如果升级后出现问题，告知用户可用 `pip install dierdanao==<旧版本号>` 回退

### 5.5 示例对话

#### uninstall 示例

用户："帮我卸载 dierdanao，数据也删掉"

- AI："记忆数据可能存在于两个位置：
  1. 项目级 `.open-mem/` —— 当前项目的数据
  2. 全局 `~/.open-mem/data/` —— 所有项目共享的数据
  
  你想删除哪些？"
- 用户："都删"
- AI 执行 `dierdanao uninstall --purge-data both`
- 回复："已卸载全部 skill，同时清除了项目级和全局记忆数据。运行 `open-mem-doctor` 验证系统中已无健康检查项。"

#### update 示例

用户："dierdanao 有新版本吗？"

- AI 执行 `dierdanao update --check-only`
- 检查结果输出后回复用户是否有新版本

用户："帮我升级到最新版"

- AI 执行 `dierdanao update`
- 升级完成后回复："已升级到 v1.2.0，SKILL.md 已重新部署。运行 `open-mem-doctor` 确认系统正常。"

---

## 6. 需求清单

### 6.1 基础卸载

- **CLI-001**: `dierdanao uninstall` 移除所有工具（opencode, claude-code, pi）项目级目录下的已部署 skill 目录
- **CLI-002**: `--tool claude-code` 只移除指定工具的 skill，其他工具的 skill 不受影响
- **CLI-003**: `--global` 从全局路径移除，而非项目级路径
- **CLI-004**: 目标目录不存在时不应报错，正常退出码 0

### 6.2 数据清理

- **CLI-005**: `--purge-data` 无值进入交互模式，列出 `.open-mem/` 和 `~/.open-mem/data/` 让用户选择
- **CLI-006**: `--purge-data project` 删除项目级 `.open-mem/`，不存在时不报错
- **CLI-007**: `--purge-data global` 删除用户级 `~/.open-mem/data/`，不存在时不报错
- **CLI-008**: `--purge-data both` 同时删除项目级和用户级数据
- **CLI-009**: `--all` 执行 skill 移除 + 交互式数据清理 + 输出 `pip uninstall` 提示

### 6.3 update 命令

- **CLI-013**: `dierdanao update` 检查 PyPI 最新版本，已是最新时输出提示并退出码 0
- **CLI-014**: `dierdanao update` 检测到新版本时执行 `pip install --upgrade` 升级 Python 包
- **CLI-015**: 升级完成后调用 `dierdanao init --force` 重新部署 SKILL.md
- **CLI-016**: `dierdanao update --check-only` 只检查版本不执行升级
- **CLI-017**: 版本检查使用 `sys.executable` 确保在 venv/全局中都正确调用 pip
- **CLI-018**: pip install 失败时输出错误并退出码 1，不影响已有安装

### 6.4 版本自动检查

- **CLI-019**: 每次 CLI 命令启动时通过 `@app.callback()` 触发后台版本检查，不阻塞命令执行
- **CLI-020**: 版本检查结果缓存到 `~/.cache/dierdanao/update-state.json`，满 24 小时才重新检查
- **CLI-021**: 缓存文件中记录 `last_check`、`current_version`、`latest_version`、`notified` 字段
- **CLI-022**: 检测到新版本时，在当前命令执行完成后输出通知到 stderr
- **CLI-023**: 同一版本仅通知一次（`notified=true` 后不再重复提示）
- **CLI-024**: `DIERDANAO_NO_UPDATE_CHECK=1` 环境变量完全禁用自动版本检查
- **CLI-025**: PyPI API 不可达时静默跳过，不报错，不影响命令正常执行

### 6.5 错误处理（update）

- **CLI-026**: `dierdanao update` 时 PyPI API 不可达，输出提示并退出码 0
- **CLI-027**: pip install 失败时保留错误信息，输出给用户，退出码 1
- **CLI-028**: init --force 失败时输出警告但不阻塞（Python 包已升级成功）

---

## 7. 测试要求

### 7.1 单元测试

| 测试模块 | 测试内容 | 覆盖率要求 |
|---------|---------|-----------|
| `test_uninstall.py` | 所有 CLI 参数、输出格式、错误处理、数据清理层级、边界场景 | 100% |
| `test_update.py` | 版本检查、缓存读写、pip 升级、通知机制、错误处理 | 100% |

### 7.2 测试用例

| 编号 | 测试函数 | 覆盖内容 |
|------|---------|---------|
| CLI-001 | `test_uninstall_removes_all_skills` | 全工具全 skill 移除 |
| CLI-002 | `test_uninstall_tool_flag` | --tool 隔离性 |
| CLI-003 | `test_uninstall_global_flag` | 全局路径卸载 |
| CLI-004 | `test_uninstall_skip_missing` | 路径不存在容错 |
| CLI-005 | `test_uninstall_purge_data_interactive` | --purge-data 交互模式 |
| CLI-006 | `test_uninstall_purge_data_project` | --purge-data project |
| CLI-007 | `test_uninstall_purge_data_global` | --purge-data global |
| CLI-008 | `test_uninstall_purge_data_both` | --purge-data both |
| CLI-009 | `test_uninstall_all_flag` | --all 完整性 |
| CLI-010 | `test_uninstall_unknown_tool` | 未知工具错误 |
| CLI-011 | `test_uninstall_shows_restart_message` | 完成提示 |
| CLI-012 | `test_uninstall_all_flag` | --all 含 pip 提示 |
| CLI-013 | `test_update_already_latest` | 已是最新版本 |
| CLI-014 | `test_update_performs_upgrade` | pip install 升级 |
| CLI-015 | `test_update_redeploys_skills` | init --force 重新部署 |
| CLI-016 | `test_update_check_only` | --check-only 不升级 |
| CLI-017 | `test_update_uses_sys_executable` | 使用当前解释器 pip |
| CLI-018 | `test_update_pip_failure` | pip install 失败处理 |
| CLI-019 | `test_auto_check_on_command` | callback 触发版本检查 |
| CLI-020 | `test_cache_throttle_24h` | 缓存 24 小时节流 |
| CLI-021 | `test_cache_format` | 缓存字段完整性 |
| CLI-022 | `test_notification_on_stderr` | 通知输出到 stderr |
| CLI-023 | `test_notification_once_per_version` | 同一版本仅通知一次 |
| CLI-024 | `test_disable_via_env_var` | 环境变量禁用检查 |
| CLI-025 | `test_pypi_unreachable_skips` | API 不可达静默跳过 |

---

## 8. 测试映射

| 编号 | 测试函数 |
|------|---------|
| CLI-001 | `test_uninstall_removes_all_skills` |
| CLI-002 | `test_uninstall_tool_flag` |
| CLI-003 | `test_uninstall_global_flag` |
| CLI-004 | `test_uninstall_skip_missing` |
| CLI-005 | `test_uninstall_purge_data_interactive` |
| CLI-006 | `test_uninstall_purge_data_project` |
| CLI-007 | `test_uninstall_purge_data_global` |
| CLI-008 | `test_uninstall_purge_data_both` |
| CLI-009 | `test_uninstall_all_flag` |
| CLI-010 | `test_uninstall_unknown_tool` |
| CLI-011 | `test_uninstall_shows_restart_message` |
| CLI-012 | `test_uninstall_all_flag` |
| CLI-013 | `test_update_already_latest` |
| CLI-014 | `test_update_performs_upgrade` |
| CLI-015 | `test_update_redeploys_skills` |
| CLI-016 | `test_update_check_only` |
| CLI-017 | `test_update_uses_sys_executable` |
| CLI-018 | `test_update_pip_failure` |
| CLI-019 | `test_auto_check_on_command` |
| CLI-020 | `test_cache_throttle_24h` |
| CLI-021 | `test_cache_format` |
| CLI-022 | `test_notification_on_stderr` |
| CLI-023 | `test_notification_once_per_version` |
| CLI-024 | `test_disable_via_env_var` |
| CLI-025 | `test_pypi_unreachable_skips` |

---

## 9. 交付物清单

| 文件 | 项目路径 | 说明 |
|------|---------|------|
| `main.py` | `src/dierdanao/cli/main.py` | init + uninstall + update 命令实现 |
| `update_cache.py` | `src/dierdanao/cli/update_cache.py` | 版本检查缓存读写、PyPI 查询 |
| `SKILL.md` | `src/dierdanao/skills/dierdanao/SKILL.md` | AI Agent Skill 文件（含 init + uninstall + update） |
| `tests/test_uninstall.py` | `tests/test_dierdanao/test_uninstall.py` | uninstall 单元测试 |
| `tests/test_update.py` | `tests/test_dierdanao/test_update.py` | update + 自动检查单元测试 |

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
- `dierdanao update` 检查 PyPI 版本，已是最新时提示并退出码 0
- `dierdanao update` 检测到新版本时执行 pip 升级 + init --force
- 每次 CLI 命令启动时后台检查版本，不阻塞命令，24 小时节流
- `DIERDANAO_NO_UPDATE_CHECK=1` 完全禁用自动检查
- 所有测试通过
