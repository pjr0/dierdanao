---
name: dierdanao
description: 管理 dierdanao skill 部署与卸载（OpenCode / Claude Code / Pi）
version: 1.1.0
---

# dierdanao

## 命令

### 部署技能

- 部署到所有工具的项目级目录: `command("dierdanao init")`
- 部署到所有工具的全局目录: `command("dierdanao init --global")`
- 只部署到指定工具: `command("dierdanao init --tool claude-code")`
- 强制覆盖已有文件: `command("dierdanao init --force")`

### 卸载技能

- 从所有工具移除: `command("dierdanao uninstall")`
- 从指定工具移除: `command("dierdanao uninstall --tool pi")`
- 移除技能 + 删除项目级数据: `command("dierdanao uninstall --purge-data project")`
- 移除技能 + 删除全局数据: `command("dierdanao uninstall --purge-data global")`
- 移除技能 + 删除全部数据: `command("dierdanao uninstall --purge-data both")`
- 完全移除（交互式）: `command("dierdanao uninstall --all")`

## 分析指引

### 安装

1. 用户说"帮我安装 dierdanao 插件"时，判断自己是什么 AI 工具（Claude Code / OpenCode / Pi），执行 `dierdanao init`
2. 如果用户指定了工具则加 `--tool` 参数

### 卸载

1. **确认数据意图**：用户说"卸载"时，先确认是否要保留记忆数据

2. **如果用户要删除数据**：记忆数据可能存在于两处，需要向用户确认：
   - 项目级 `.open-mem/` —— 当前项目的数据
   - 用户级全局 `~/.open-mem/data/` —— 所有项目共享的数据

3. **根据用户选择执行**：
   - 只删项目级 → `dierdanao uninstall --purge-data project`
   - 只删全局 → `dierdanao uninstall --purge-data global`
   - 全部删除 → `dierdanao uninstall --purge-data both`
   - 不确定 → 列出两个位置让用户选择，再执行

4. **验证**：卸载后运行 `open-mem-doctor --output json` 验证状态

## 支持的工具路径

| 工具 | 项目级路径 | 全局路径 |
|------|-----------|---------|
| OpenCode | `.opencode/skills/<skill>/SKILL.md` | `~/.config/opencode/skills/<skill>/SKILL.md` |
| Claude Code | `.claude/skills/<skill>/SKILL.md` | `~/.claude/skills/<skill>/SKILL.md` |
| Pi | `.pi/skills/<skill>/SKILL.md` | `~/.pi/agent/skills/<skill>/SKILL.md` |

## 数据目录

open-mem 使用两级数据目录，卸载时需注意：

| 层级 | 路径 | 说明 |
|------|------|------|
| 项目级 | `<project>/.open-mem/` | 项目目录下，open-mem 自动检测并优先使用 |
| 用户级全局 | `~/.open-mem/data/` | 全局回退，项目级不存在时使用 |
