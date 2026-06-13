---
name: dierdanao
description: 管理 dierdanao skill 部署、卸载与自动更新（OpenCode / Claude Code / Pi）
version: 2.0.0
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

### 更新技能

- 检查是否有新版本: `command("dierdanao update --check-only")`
- 升级到最新版: `command("dierdanao update")`

## 自动更新

dierdanao 在每次 CLI 调用时会在后台自动检查 PyPI 新版本（24 小时内不重复检查），检测到新版本时在当前命令完成后输出提示：

```
dierdanao X.Y.Z available (current A.B.C). Run 'dierdanao update' to upgrade.
```

可通过环境变量禁用：`DIERDANAO_NO_UPDATE_CHECK=1`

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

### 更新

1. **检查更新**：用户说"检查更新"、"有没有新版本"时，执行 `dierdanao update --check-only`
2. **执行升级**：用户说"更新"、"升级到最新版"时，执行 `dierdanao update`
3. **验证**：升级后运行 `open-mem-doctor --output json` 确认系统正常
4. **版本回退**：如果升级后出现问题，可用 `pip install dierdanao==<旧版本号>` 回退

### 自动更新

- dierdanao 会在每次 CLI 命令启动时自动检查版本，这是正常行为
- 如果用户不希望自动检查，可以设置 `DIERDANAO_NO_UPDATE_CHECK=1`
- 自动更新不阻塞当前命令，通知在命令完成后输出到 stderr
- 同一版本仅通知一次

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
