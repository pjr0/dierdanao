---
name: dierdanao
description: 管理 dierdanao skill 部署与卸载（OpenCode / Claude Code / Pi）
version: 1.0.0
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
- 移除 skill 的同时删除记忆数据: `command("dierdanao uninstall --purge-data")`
- 完全移除（skill + 数据 + pip 提示）: `command("dierdanao uninstall --all")`

## 分析指引

1. **安装场景**：用户说"帮我安装 dierdanao 插件"时，判断自己是什么 AI 工具（Claude Code / OpenCode / Pi），执行 `dierdanao init`（不加 `--tool` 会部署到全部工具）；如果用户指定了工具则按指定执行
2. **卸载场景**：用户说"帮我卸载"时，执行 `dierdanao uninstall`；如果用户说"完全卸载"则使用 `dierdanao uninstall --all`
3. **验证**：安装/卸载后执行 `open-mem-doctor --output json` 验证状态

## 支持的工具路径

| 工具 | 项目级路径 | 全局路径 |
|------|-----------|---------|
| OpenCode | `.opencode/skills/<skill>/SKILL.md` | `~/.config/opencode/skills/<skill>/SKILL.md` |
| Claude Code | `.claude/skills/<skill>/SKILL.md` | `~/.claude/skills/<skill>/SKILL.md` |
| Pi | `.pi/skills/<skill>/SKILL.md` | `~/.pi/agent/skills/<skill>/SKILL.md` |
