---
name: ai-auto-install
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# AI Agent 自主安装

核心定位：让用户在 GitHub/Gitee 上看到项目后，只需复制一个链接给 AI Agent，AI 即可自主完成从环境探测到验证的全过程安装。零手动命令。

## 1. 项目概述

### 1.1 使命定义

提供一套 AI Agent 友好的安装入口，由三个文件协同工作：

| 文件 | 角色 | 受众 |
|------|------|------|
| `AI-INSTALL.md` | 安装剧本（自包含提示词） | AI Agent |
| `install.sh` | 环境检查 + pip 安装 | AI Agent 调用 |
| `README.md` | 引导用户复制链接 | 人类用户 |

### 1.2 核心目标

- **一键复制**：用户只需复制一个 raw URL 给 AI 即可启动
- **完全自主**：AI 探测环境 → 确认配置 → 安装 → 部署技能 → 验证，全流程无需人工
- **容错自愈**：内置异常速查表，AI 遇到错误可自行诊断修复
- **交互最小化**：仅在关键节点（安装范围、工具身份、Embedding 地址）向用户确认

### 1.3 设计决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 提示词载体 | 独立 `AI-INSTALL.md` 文件 | 比 README 内嵌更完整；raw URL 可直接喂给 AI |
| 仓库地址 | Gitee 主站 + GitHub 镜像备选 | 优先 Gitee 用户体验，GitHub 做 fallback |
| install.sh 角色 | 轻量：环境检查 + pip install | 不承担交互和技能部署，保持 shell 简单稳健 |
| AI 交互模式 | 确认关键配置后自动执行 | 不打扰用户，但关键决策点需用户知情 |

---

## 2. 核心功能规格

### 2.1 AI-INSTALL.md 结构

```
Preamble (身份声明 + 行为规则)
Phase 0: 探测环境 — 3 个交互确认
Phase 1: git clone + bash install.sh
Phase 2: dierdanao init (部署技能)
Phase 3: open-mem-doctor (验证)
Phase 4: 收尾清理
Error Guide (异常速查表)
命令速查表
```

### 2.2 各 Phase 行为需求

#### AIINSTALL-001: Phase 0 — 安装范围确认

AI Agent 询问用户安装到当前项目还是全局。用户不回答时默认当前项目。

- 当前项目：技能部署到项目级 `.claude/skills/`（或对应工具路径），数据存项目 `.open-mem/`
- 全局：技能部署到 `~/.claude/skills/`，数据存 `~/.open-mem/data/`

#### AIINSTALL-002: Phase 0 — 工具身份检测

AI Agent 通过检查自身可访问的系统特征来自动判断工具类型：

| 特征 | 判定为 |
|------|--------|
| `.claude/` 相关特征 | `claude-code` |
| `.opencode/` 相关特征 | `opencode` |
| `.pi/` 相关特征 | `pi` |

无法确定时询问用户。

#### AIINSTALL-003: Phase 0 — Embedding 服务地址确认

AI Agent 询问 Embedding 服务地址。用户不回答时默认 `http://localhost:8080/v1`。

#### AIINSTALL-004: Phase 1 — 代码获取

```bash
git clone https://gitee.com/pjr0/dierdanao.git /tmp/dierdanao-install
```

失败时尝试 GitHub 镜像 `https://github.com/pjr0/dierdanao.git`。`/tmp/dierdanao-install` 已存在时先 `rm -rf`。

#### AIINSTALL-005: Phase 1 — install.sh 结构化输出解析

AI Agent 通过行前缀标签判断每步状态：

| 标签 | 含义 | AI 行为 |
|------|------|---------|
| `[CHECK]` | 正在检查 | 继续等待 |
| `[STEP]` | 正在执行步骤 | 继续等待 |
| `[PASS]` | 步骤成功 | 继续下一步 |
| `[WARN]` | 非致命问题 | 记录警告，继续 |
| `[FAIL]` | 致命错误 | 停止，查速查表 |

脚本以非零退出码结束时，AI 捕获最后 20 行输出，对照速查表诊断。

#### AIINSTALL-006: Phase 2 — 技能部署验证

执行 `dierdanao init` 后，AI Agent 必须验证目标路径下确实出现了 SKILL.md 文件：

| 工具 | 项目级路径 |
|------|-----------|
| Claude Code | `.claude/skills/open-mem/SKILL.md` |
| OpenCode | `.opencode/skills/open-mem/SKILL.md` |
| Pi | `.pi/skills/open-mem/SKILL.md` |

#### AIINSTALL-007: Phase 3 — 健康验证

```bash
open-mem-doctor --output json
```

AI Agent 解析返回的 JSON，检查 `overall_status` 字段：
- `"healthy"` → 安装成功
- `"degraded"` → 部分可用，继续
- `"unhealthy"` → 逐项排查失败检查，查速查表

#### AIINSTALL-008: Phase 4 — 收尾

删除临时仓库 `rm -rf /tmp/dierdanao-install`，向用户报告结果摘要。

### 2.3 异常速查表

AI-INSTALL.md 内置包含以下异常映射：

| 症状 | 可能原因 | AI 行动 |
|------|---------|---------|
| git clone 网络错误 | Gitee 不可达 | 尝试 GitHub 镜像 |
| git clone 目录已存在 | 上次残留 | `rm -rf` 重试 |
| pip install 权限错误 | 用户 pip 配置 | 尝试 `--user` 或建议 sudo |
| pip install Python 版本 | < 3.10 | 提示升级 |
| pip install 依赖冲突 | venv 冲突 | 建议创建虚拟环境 |
| open-mem init 失败 | Embedding 不通 | 检查 URL，提示启动服务 |
| dierdanao 找不到 | PATH 未刷新 | `hash -r` 或 `python3 -m dierdanao` |
| faiss import 失败 | 缺少 libopenblas | 提示安装系统库 |

### 2.4 README.md AI 安装入口

#### AIINSTALL-009: 指向 AI-INSTALL.md

README 中 "AI 自主安装" 小节不内嵌提示词，改为指向 raw URL：

```
https://gitee.com/pjr0/dierdanao/raw/main/AI-INSTALL.md
```

同时提供离线备选方案：复制 `AI-INSTALL.md` 文件内容直接粘贴。

---

## 3. install.sh 接口定义

### 3.1 职责边界

install.sh 不承担交互、技能部署（`dierdanao init`）、验证（`open-mem-doctor`）。只做：

1. Python 版本检查 (>= 3.10)
2. `pip install -e .`
3. Embedding 配置检查 + `open-mem init` (可选)

### 3.2 结构化输出规范

#### AIINSTALL-010: 标签前缀

每行关键输出以 `[TAG]` 开头，6 种标签：

| 标签 | 语义 |
|------|------|
| `[CHECK]` | 环境/版本检查 |
| `[STEP]` | 开始执行步骤 |
| `[PASS]` | 步骤成功 |
| `[FAIL]` | 致命错误，脚本将退出 |
| `[WARN]` | 非致命问题，继续执行 |
| `[INFO]` | 诊断信息 |

#### AIINSTALL-011: pip install 错误信息完整保留

失败时输出完整 stderr 尾部（至少 20 行），不截断。成功时输出最后 3 行。

#### AIINSTALL-012: open-mem init 诊断信息保留

失败时保留 stderr 并输出诊断提示（如建议 `curl $EMBED_URL/models`），不丢弃到 `/dev/null`。

#### AIINSTALL-013: 退出码

任何 `[FAIL]` 步骤使脚本以非零退出码终止。

---

## 4. 配置与环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `OPENMEM_EMBEDDING_BASE_URL` | Embedding API 地址 | (空，install.sh 会 WARN) |
| `OPENMEM_EMBEDDING_API_KEY` | API 密钥 | (空) |

---

## 5. AI Agent 分析指引

### 5.1 启动安装

AI Agent 收到 `AI-INSTALL.md` 的 raw URL 后，先通过 WebFetch 或直接读取（用户粘贴内容时）获取完整提示词，然后严格按 Phase 顺序执行。

### 5.2 关键原则

1. **每步报告**：每个 Phase 完成后向用户报告 `[OK]` 或 `[FAIL]` + 原因
2. **遇到失败先查表**：不猜测、不跳过，对照速查表行动
3. **默认值优先**：用户不回答时使用默认值，不反复追问
4. **验证不可跳过**：`open-mem-doctor --output json` 是必经步骤

### 5.3 命令速查

| 步骤 | 命令 |
|------|------|
| 克隆仓库 | `git clone https://gitee.com/pjr0/dierdanao.git /tmp/dierdanao-install` |
| 安装 | `cd /tmp/dierdanao-install && bash install.sh` |
| 部署技能 (Claude Code, 项目级) | `dierdanao init --tool claude-code` |
| 部署技能 (全部工具, 全局) | `dierdanao init --global` |
| 验证 | `open-mem-doctor --output json` |
| 清理 | `rm -rf /tmp/dierdanao-install` |
