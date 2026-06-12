---
name: dierdanao-uninstall
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# dierdanao uninstall

从 AI 工具（OpenCode / Claude Code / Pi）的 skill 目录中移除已部署的 SKILL.md 文件。

## CLI

```
dierdanao uninstall [--global] [--tool <name>] [--purge-data] [--all]
```

### 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--global` | flag | 从全局 skill 目录移除 | False |
| `--tool` | str | 目标工具：opencode, claude-code, pi | 全部 |
| `--purge-data` | flag | 同时删除 .open-mem/ 记忆数据 | False |
| `--all` | flag | 移除 skill + 删除数据 + 提示 pip uninstall | False |

## 需求

### 基础卸载

- **UNINSTALL-001**: `dierdanao uninstall` 移除所有工具（opencode, claude-code, pi）项目级目录下已部署的 skill 目录
- **UNINSTALL-002**: `--tool claude-code` 只移除指定工具的 skill，其他工具的 skill 不受影响
- **UNINSTALL-003**: `--global` 从全局路径（`~/.claude/skills/` 等）移除
- **UNINSTALL-004**: 目标目录不存在时不应报错，正常退出码 0

### 数据清理

- **UNINSTALL-005**: `--purge-data` 删除当前目录下的 `.open-mem/` 目录（含所有记忆数据）
- **UNINSTALL-006**: `--purge-data` 时如果 `.open-mem/` 不存在，不应报错
- **UNINSTALL-007**: `--all` 同时执行 skill 移除 + 数据删除 + 输出 `pip uninstall` 提示

### 错误处理

- **UNINSTALL-008**: 指定未知的 `--tool` 值时输出错误信息并退出码 1
- **UNINSTALL-009**: 卸载完成后输出 "Done. Restart your AI agent" 提示

## 支持的工具路径

| 工具 | 项目级路径 | 全局路径 |
|------|-----------|---------|
| OpenCode | `.opencode/skills/<name>/SKILL.md` | `~/.config/opencode/skills/<name>/SKILL.md` |
| Claude Code | `.claude/skills/<name>/SKILL.md` | `~/.claude/skills/<name>/SKILL.md` |
| Pi | `.pi/skills/<name>/SKILL.md` | `~/.pi/agent/skills/<name>/SKILL.md` |

## 测试要求

- 每个 UNINSTALL-NNN 需求至少对应一条测试
- 测试函数 docstring 首行引用需求编号
- 验证通过以下覆盖检查：

```bash
diff <(grep -o 'UNINSTALL-[0-9]\+' docs/specs/dierdanao-uninstall.md | sort) \
     <(grep -o 'UNINSTALL-[0-9]\+' tests/test_cli_uninstall.py | sort)
```
