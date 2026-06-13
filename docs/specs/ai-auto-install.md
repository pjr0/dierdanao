---
name: ai-auto-install
version: 2.1.0
status: stable
last_updated: 2026-06-13
---

# AI Agent 自主安装

核心定位：让用户在 Gitee 上看到项目后，只需复制一个链接给 AI Agent，AI 即可自主完成从环境探测到验证的全过程安装。零手动命令。

## 1. 项目概述

### 1.1 使命定义

提供一套 AI Agent 友好的安装入口，由三个文件协同工作：

| 文件 | 角色 | 受众 |
|------|------|------|
| `AI-INSTALL.md` | 安装剧本（自包含提示词） | AI Agent |
| `install.sh` | 环境检查 + 安装（PyPI 优先，git clone 回退） | AI Agent 调用（回退通道） |
| `README.md` | 引导用户复制链接 | 人类用户 |

### 1.2 核心目标

- **一键复制**：用户只需复制一个 raw URL 给 AI 即可启动
- **完全自主**：AI 探测环境 → 确认配置 → 安装 → 部署技能 → 验证，全流程无需人工
- **PyPI 优先**：`pip install dierdanao` 为第一安装路径，git clone 作为网络不可达等场景的回退
- **容错自愈**：内置异常速查表，AI 遇到错误可自行诊断修复
- **交互最小化**：仅在关键节点（安装范围、工具身份、Embedding 地址）向用户确认

### 1.3 设计决策

| 决策 | 选择 | 理由 |
|------|------|------|
| 提示词载体 | 独立 `AI-INSTALL.md` 文件 | 比 README 内嵌更完整；raw URL 可直接喂给 AI |
| install.sh 角色 | 轻量：环境检查 + pip install（PyPI 优先，本地源回退） | 仅用于回退通道；快速通道走 AI 直接 pip install |
| Phase 1 结构 | 双通道：Path A (PyPI) + Path B (git clone 回退) | 正常网络下仅需一条命令，无需 clone 整个仓库 |
| Embedding init 归属 | 快速通道由 AI 显式执行，回退通道在 install.sh 内 | 避免 install.sh 的职责膨胀，同时快速通道不丢失初始化步骤 |
| AI 交互模式 | 确认关键配置后自动执行 | 不打扰用户，但关键决策点需用户知情 |

---

## 2. 核心功能规格

### 2.1 AI-INSTALL.md 结构

```
Preamble (身份声明 + 行为规则)
Phase 0: 探测环境 — 3 个交互确认
Phase 1:
  ├── Path A (快速通道): python3 版本检查 → 读取旧版本号 → pip install dierdanao → 版本对比报告 → Embedding init (--write-config)
  └── Path B (回退通道): git clone → bash install.sh（内含版本检测 + PyPI 优先安装 + Embedding init with --write-config）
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

#### AIINSTALL-003a: Phase 0 — API Key 确认与保存授权

如果用户需要使用非默认 API Key（即非 `sk-noop`），AI Agent 执行以下步骤：

1. **询问 API Key**：`"你的 Embedding 服务需要 API Key 吗？如有请提供，没有则留空。"`
   - 用户留空 → 使用默认 `sk-noop`，不触发后续流程
   - 用户提供 key → 记录为 `$API_KEY`

2. **征求保存授权**（仅当 API Key 非默认时）：
   ```
   "检测到非默认 API Key。是否将它保存到配置文件 (~/.open-mem/config.yaml)？
   保存后每次使用无需重复设置；不保存则需要每次通过环境变量传入。"
   ```
   - **用户同意保存** → AI 后续使用 `open-mem init --write-config`（写入全部字段）
   - **用户拒绝保存** → AI 后续使用 `open-mem init --write-config --no-api-key`（不写 api_key），**同时告知用户如何通过环境变量传入**（AIINSTALL-020）

#### AIINSTALL-004: Phase 1 — Python 版本检查（Path A 入口）

AI Agent 在尝试 pip install 前，先检查 Python 版本 >= 3.10：

```bash
python3 --version  # 或 python --version
```

版本 >= 3.10 继续 Path A，否则提示用户升级 Python。

#### AIINSTALL-005: Phase 1 Path A — PyPI 安装（含版本检测）

执行 pip install 前，先读取当前已安装版本（AIINSTALL-017）：

```bash
python3 -c "import dierdanao; print(dierdanao.__version__)" 2>/dev/null || echo "not_installed"
```

记录输出为 `$OLD_VER`。

```bash
pip install dierdanao
```

执行结果判定：

| 退出码 | 含义 | AI 行为 |
|--------|------|---------|
| 0 | pip 执行成功 | 读取新版本号（AIINSTALL-018），对比判定类型 |
| 非零 | 安装失败 | 捕获错误输出，切换到 Path B（AIINSTALL-006） |

成功后的验证（AIINSTALL-018）：

1. 读取新版本：`python3 -c "import dierdanao; print(dierdanao.__version__)"` 输出版本号
2. 与 `$OLD_VER` 对比：

| 对比结果 | 报告类型 | AI 行为 |
|---------|---------|---------|
| `$OLD_VER` 为 not_installed | 全新安装 | `[OK] dierdanao X.Y.Z installed` → 继续 Path A |
| `$OLD_VER` = `$NEW_VER` | 已是最新版 | `[OK] dierdanao X.Y.Z already latest, skipped` → 跳过 Embedding init，直接 Phase 2 |
| `$OLD_VER` ≠ `$NEW_VER` | 版本升级 | `[OK] dierdanao upgraded: X.Y.Z → A.B.C` → 继续 Path A |

3. `dierdanao --help` 正常输出，退出码 0

版本已最新时跳过整个 Embedding init 和 `dierdanao init` 步骤，直接进入 Phase 3 验证。

#### AIINSTALL-006: Phase 1 Path B — git clone 回退

当 Path A 失败时切换到回退通道：

```bash
# 1. 清理旧临时目录（如存在）
rm -rf /tmp/dierdanao-install

# 2. 克隆仓库（Gitee 优先，失败时自动切 GitHub）
git clone https://gitee.com/pjr0/dierdanao.git /tmp/dierdanao-install || \
  git clone https://github.com/pjr0/dierdanao.git /tmp/dierdanao-install
```

克隆成功后：

```bash
# 3. 执行 install.sh
cd /tmp/dierdanao-install && bash install.sh
```

install.sh 内部采用 PyPI 优先策略（详见 AIINSTALL-008）。

监控 install.sh 的结构化输出（行前缀标签系统见 AIINSTALL-013）：
- `[FAIL]` → 停止，查异常速查表
- 非零退出 → 捕获最后 20 行，对照速查表诊断

git clone 失败时提示用户检查网络连接，稍后重试。

#### AIINSTALL-007: Phase 1 — Embedding 初始化（Path A，含配置持久化）

Path A 成功安装后，AI Agent 设置 Embedding 环境变量并执行初始化（AIINSTALL-019），流程如下：

```bash
# 1. 设置环境变量（来自 Phase 0.3 / 0.3a 确认值）
export OPENMEM_EMBEDDING_BASE_URL=$EMBED_URL
export OPENMEM_EMBEDDING_API_KEY=$API_KEY

# 2. 执行初始化（根据 Phase 0.3a 用户授权决定 --write-config 还是 --no-api-key）
open-mem init --write-config           # 用户同意保存 API Key
# 或
open-mem init --write-config --no-api-key  # 用户拒绝保存 API Key
```

行为：
- 地址为默认 `http://localhost:8080/v1` → 直接运行 `open-mem init`（不写配置）
- 地址非默认、用户同意保存 API Key → `open-mem init --write-config`（写入 base_url + api_key + model）
- 地址非默认、用户拒绝保存 API Key → `open-mem init --write-config --no-api-key`（仅写入 base_url 和 model），**并按 AIINSTALL-020 告知用户环境变量用法**
- `--write-config` 写入前会读取现有 config.yaml，仅更新 `embedding` 部分，不覆盖其他配置

- 成功 → 继续 Phase 2
- 失败 → 提示用户检查 Embedding 服务，确认地址是否正确，可重试或手动跳过

Path B 中此步骤由 install.sh 内部处理，AI Agent 无需额外操作。install.sh 检测到 `OPENMEM_EMBEDDING_BASE_URL` 已设置时，调用 `open-mem init --write-config --json`。

---

#### AIINSTALL-017: Phase 1 — 版本读取

所有安装路径（Path A、Path B、手动 install.sh）在执行安装前必须先读取本地当前安装的 dierdanao 版本：

```bash
python3 -c "import dierdanao; print(dierdanao.__version__)" 2>/dev/null || echo "not_installed"
```

- 命令成功 → 记录版本号为 `$OLD_VER`
- 命令失败（模块不存在）→ 记录 `$OLD_VER=not_installed`
- 此步骤用于判断是「全新安装」「版本升级」还是「重复安装」

#### AIINSTALL-018: Phase 1 — 版本对比与报告

安装完成后再次读取版本号并与 `$OLD_VER` 对比，判定操作类型：

| `$OLD_VER` | `$NEW_VER` | 判定 | 报告输出 |
|-----------|-----------|------|---------|
| `not_installed` | `X.Y.Z` | 全新安装 | `[PASS] dierdanao X.Y.Z installed` |
| `X.Y.Z` | `X.Y.Z` | 已是最新版 | `[INFO] dierdanao X.Y.Z already latest, skipping` |
| `X.Y.Z` | `A.B.C` | 版本升级 | `[PASS] dierdanao upgraded: X.Y.Z → A.B.C` |

版本已最新时的行为：
- Path A：跳过 Embedding init 和 Phase 2（`dierdanao init`），直接进入 Phase 3 健康验证
- Path B / install.sh：跳过 Embedding init，输出 `[INFO]` 后正常退出（退出码 0）

版本升级或全新安装时继续执行后续步骤。

#### AIINSTALL-019: Phase 1 — Embedding 配置持久化（--write-config / --no-api-key）

`open-mem init --write-config` 的行为要求：

1. **触发条件**：仅在用户确认的 Embedding 地址非默认 `http://localhost:8080/v1` 时传入 `--write-config`
2. **读取现有配置**：如果 `~/.open-mem/config.yaml` 已存在，先读取完整内容
3. **合并写入**：仅更新 `embedding` 部分，保留其他已有配置（如 `memory`、`time_decay`）
4. **写入内容**（取决于是否传 `--no-api-key`）：

   完整写入（不传 `--no-api-key`）：
   ```yaml
   embedding:
     base_url: "<确认的地址>"
     api_key: "<确认的 key 或 sk-noop>"
     model: "default"
   ```

   跳过 api_key（传 `--no-api-key`）：
   ```yaml
   embedding:
     base_url: "<确认的地址>"
     model: "default"
   ```
5. **写入路径**：`~/.open-mem/config.yaml`（来自 `Settings.DEFAULT_CONFIG_PATH`）
6. **目录创建**：如果 `~/.open-mem/` 不存在，自动创建
7. **默认值跳过**：地址为默认 `http://localhost:8080/v1` 时，不写入配置文件（避免冗余写入）

#### AIINSTALL-020: Phase 0 — API Key 不保存时的用户指引

当用户拒绝将 API Key 保存到配置文件时，AI Agent 必须在安装流程中（Phase 0.3a 之后、Phase 1 开始前或 Phase 4 收尾时）明确告知用户如何通过环境变量传入：

```
你的 API Key 没有保存到配置文件。
每次使用 open-mem 前，需要设置环境变量：

  export OPENMEM_EMBEDDING_API_KEY=你的APIKey

也可以将此行添加到 shell 配置文件（~/.bashrc、~/.zshrc 等）
使其永久生效，无需每次手动设置。
```

指引输出要求：
- 使用用户能直接复制粘贴的命令格式
- 说明临时设置（当前会话）和永久设置（写入 shell profile）两种方式
- 告知配置文件路径 `~/.open-mem/config.yaml`，以便用户后续可手动编辑添加

---

#### AIINSTALL-008: Phase 2 — 技能部署验证

执行 `dierdanao init` 后，AI Agent 必须验证目标路径下确实出现了 SKILL.md 文件：

| 工具 | 项目级路径 |
|------|-----------|
| Claude Code | `.claude/skills/open-mem/SKILL.md` |
| OpenCode | `.opencode/skills/open-mem/SKILL.md` |
| Pi | `.pi/skills/open-mem/SKILL.md` |

根据 Phase 0.1 的安装范围选择项目级或全局路径。

#### AIINSTALL-009: Phase 3 — 健康验证

```bash
open-mem-doctor --output json
```

AI Agent 解析返回的 JSON，检查 `overall_status` 字段：
- `"healthy"` → 安装成功
- `"degraded"` → 部分可用，继续
- `"unhealthy"` → 逐项排查失败检查，查速查表

#### AIINSTALL-010: Phase 4 — 收尾

```bash
# 仅 Path B 需清理
rm -rf /tmp/dierdanao-install
```

向用户报告结果摘要：安装方式（PyPI / git clone）、版本号、检查项通过/警告/失败计数。

### 2.3 异常速查表

AI-INSTALL.md 内置包含以下异常映射：

| 症状 | 可能原因 | AI 行动 |
|------|---------|---------|
| `pip install dierdanao` 失败（网络错误） | PyPI 不可达 | 切换到 Path B git clone 安装 |
| `pip install dierdanao` 失败（依赖冲突） | 已有包版本不兼容 | 尝试虚拟环境 `python3 -m venv /tmp/dierdanao-venv && source /tmp/dierdanao-venv/bin/activate && pip install dierdanao`，仍失败则切 Path B |
| `pip install dierdanao` 成功但 `dierdanao --help` 失败 | 安装不完整 | 切换到 Path B git clone 安装 |
| git clone 网络错误 | Gitee 不可达 | 尝试 GitHub 源：`git clone https://github.com/pjr0/dierdanao.git /tmp/dierdanao-install`，仍失败则提示用户检查网络 |
| git clone 目录已存在 | 上次残留 | `rm -rf` 重试 |
| pip install 权限错误 | 用户 pip 配置 | 尝试 `pip install --user` 或建议 sudo |
| pip install Python 版本 | < 3.10 | 提示升级 |
| open-mem init 失败（Path A） | Embedding 不通 | 检查 URL，提示启动服务，确认 `OPENMEM_EMBEDDING_BASE_URL` |
| open-mem init 失败（Path B / install.sh） | Embedding 不通 | 检查 URL，提示启动服务，重试或手动跳过 |
| dierdanao 命令找不到 | PATH 未刷新 | `hash -r`（bash/zsh）或 `rehash`（fish），或用 `python3 -m dierdanao` 代替 |
| faiss import 失败 | 缺少 libopenblas | 提示安装系统库 |
| open-mem-doctor 某项 FAIL | 具体看 `status` 字段 | 根据失败检查项描述排查，常见：Embedding 不通、数据目录权限不足 |
| 安装完成后 AI 无法调用 skill | skill 文件路径不对 | 检查 `dierdanao init` 输出，确认文件在正确的工具 skill 目录下 |
| `/tmp/dierdanao-install` 空间不足 | /tmp 太小 | 换到有空间的目录：`git clone ... ~/dierdanao-install` |

### 2.4 README.md AI 安装入口

#### AIINSTALL-011: 指向 AI-INSTALL.md

README 中 "AI 自主安装" 小节不内嵌提示词，改为指向 raw URL：

```
https://gitee.com/pjr0/dierdanao/raw/main/AI-INSTALL.md（备选：https://github.com/pjr0/dierdanao/raw/main/AI-INSTALL.md）
```

同时提供离线备选方案：复制 `AI-INSTALL.md` 文件内容直接粘贴。

---

## 3. install.sh 接口定义

### 3.1 职责边界

install.sh 用于 Phase 1 Path B（git clone 回退通道）。职责：

1. Python 版本检查 (>= 3.10)
2. 读取本地当前版本号（AIINSTALL-017）
3. `pip install dierdanao`（PyPI 优先）
4. PyPI 失败时 `pip install -e .`（从本地源 build）
5. 版本对比报告（AIINSTALL-018）
6. Embedding 环境变量检查 + `open-mem init --write-config`（可选，AIINSTALL-019）

install.sh **不在**快速通道（Path A）中执行——快速通道由 AI Agent 直接调用 pip。

#### AIINSTALL-012: install.sh 版本检测 + 双模式逻辑

install.sh 执行安装前先读取当前已安装版本：

```bash
# 读取当前版本（可能为空）
CURRENT_VER=$(python3 -c "import dierdanao; print(dierdanao.__version__)" 2>/dev/null || echo "")
if [ -n "$CURRENT_VER" ]; then
    echo "[CHECK] Currently installed: dierdanao $CURRENT_VER"
fi
```

然后执行安装，安装后再次读取版本并对比报告：

```bash
# Mode 1: PyPI install (primary)
pip install dierdanao

# Mode 2: Local source build (fallback, only reached on PyPI failure)
pip install -e .
```

版本对比报告规则（AIINSTALL-018）：

```bash
NEW_VER=$(python3 -c "import dierdanao; print(dierdanao.__version__)" 2>/dev/null || echo "unknown")
if [ -z "$CURRENT_VER" ] && [ -n "$NEW_VER" ]; then
    echo "[PASS] dierdanao $NEW_VER installed"          # 全新安装
elif [ "$CURRENT_VER" = "$NEW_VER" ]; then
    echo "[INFO] dierdanao $NEW_VER already latest"      # 已是最新版
elif [ -n "$CURRENT_VER" ] && [ -n "$NEW_VER" ]; then
    echo "[PASS] dierdanao upgraded: $CURRENT_VER → $NEW_VER"  # 版本升级
fi
```

当 install.sh 在已 clone 的仓库目录内执行时：
- 先尝试 `pip install dierdanao`（从 PyPI 获取最新发布版）
- 失败后再尝试 `pip install -e .`（从本地仓库源码安装）
- 每次安装尝试后都执行版本对比报告

### 3.2 结构化输出规范

#### AIINSTALL-013: 标签前缀

每行关键输出以 `[TAG]` 开头，6 种标签：

| 标签 | 语义 |
|------|------|
| `[CHECK]` | 环境/版本检查 |
| `[STEP]` | 开始执行步骤 |
| `[PASS]` | 步骤成功 |
| `[FAIL]` | 致命错误，脚本将退出 |
| `[WARN]` | 非致命问题，继续执行 |
| `[INFO]` | 诊断信息 |

#### AIINSTALL-014: pip install 错误信息完整保留

失败时输出完整 stderr 尾部（至少 20 行），不截断。成功时输出最后 3 行。

PyPI 安装失败切换到本地 build 时，输出 `[INFO] PyPI install failed, falling back to local build`。

#### AIINSTALL-015: open-mem init 诊断信息保留

失败时保留 stderr 并输出诊断提示（如建议 `curl $EMBED_URL/models`），不丢弃到 `/dev/null`。

#### AIINSTALL-016: 退出码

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

### 5.2 Phase 1 决策树

```
Phase 1 入口
    │
    ├── 检查 Python >= 3.10
    │     ├── 通过 → 读取当前版本号 ($OLD_VER)
    │     │     ├── 已安装 → pip install dierdanao
    │     │     │     ├── 成功 → 读新版本号 → 对比判定
    │     │     │     │     ├── 已最新 → 跳过后续，直接 Phase 3
    │     │     │     │     ├── 升级 → Embedding init --write-config → Phase 2
    │     │     │     │     └── 全新 → Embedding init --write-config → Phase 2
    │     │     │     └── 失败 → 切 Path B
    │     │     └── 未安装 → pip install dierdanao → 同上
    │     └── 失败 → 提示升级，中止
    │
    └── Path B: git clone + install.sh
          ├── install.sh: 读取当前版本 → pip install dierdanao (PyPI)
          │     ├── 成功 → 版本对比 → open-mem init --write-config → 继续
          │     └── 失败 → pip install -e . (本地 build)
          │           ├── 成功 → 版本对比 → open-mem init --write-config → 继续
          │           └── 失败 → 查速查表
          └── 整体失败 → 查速查表
```

### 5.3 关键原则

1. **每步报告**：每个 Phase 完成后向用户报告 `[OK]` 或 `[FAIL]` + 原因
2. **遇到失败先查表**：不猜测、不跳过，对照速查表行动
3. **默认值优先**：用户不回答时使用默认值，不反复追问
4. **验证不可跳过**：`open-mem-doctor --output json` 是必经步骤
5. **Path A 失败自动切 Path B**：AI Agent 不应在 PyPI 失败后停留，应自动回退

### 5.4 命令速查

| 步骤 | 命令 |
|------|------|
| Python 版本检查 | `python3 --version` |
| 读取当前版本 | `python3 -c "import dierdanao; print(dierdanao.__version__)"` |
| PyPI 安装（Path A） | `pip install dierdanao` |
| 克隆仓库（Path B） | `git clone https://gitee.com/pjr0/dierdanao.git /tmp/dierdanao-install` 或 `git clone https://github.com/pjr0/dierdanao.git /tmp/dierdanao-install` |
| 回退安装（Path B） | `cd /tmp/dierdanao-install && bash install.sh` |
| Embedding init（Path A） | `export OPENMEM_EMBEDDING_BASE_URL=http://localhost:8080/v1 && open-mem init --write-config` |
| 部署技能 | `dierdanao init --tool <claude-code\|opencode\|pi>` |
| 部署技能（全部工具, 全局） | `dierdanao init --global` |
| 验证 | `open-mem-doctor --output json` |
| 清理 | `rm -rf /tmp/dierdanao-install` |

---

---

## 6. v2.0.0 → v2.1.0 变更日志

| 变更 | 说明 |
|------|------|
| 版本检测 | 新增 AIINSTALL-017~018：所有安装路径执行前读取当前版本，安装后对比报告（全新/升级/已最新） |
| 配置持久化 | 新增 AIINSTALL-019：`open-mem init --write-config` 将 Embedding 配置写入 `~/.open-mem/config.yaml`（合并模式），支持 `--no-api-key` 跳过敏感字段 |
| API Key 确认与授权 | 新增 AIINSTALL-003a：Phase 0 增加 API Key 询问 + 用户保存授权流程 |
| 用户指引 | 新增 AIINSTALL-020：用户拒绝保存 API Key 时，AI 告知环境变量用法 |
| AIINSTALL-005 更新 | Path A 增加版本读取和对比步骤，已最新时跳过后续操作 |
| AIINSTALL-007 更新 | `open-mem init` → `open-mem init --write-config`（非默认地址时），根据授权决定 `--no-api-key` |
| AIINSTALL-012 更新 | install.sh 增加版本检测 + 对比报告逻辑 |
| 决策树更新 | Phase 1 决策树增加版本检测分支 |

## 7. v1.0.0 → v2.0.0 变更日志

| 变更 | 说明 |
|------|------|
| Phase 1 重写 | 从单路径 git clone 改为双通道：PyPI 优先 + git clone 回退 |
| Python 版本检查 | 从 install.sh 内移到 AI Agent 显式步骤（AIINSTALL-004） |
| Embedding init | 快速通道由 AI-INSTALL.md 显式写出（AIINSTALL-007），不再仅由 install.sh 处理 |
| install.sh 更新 | `pip install -e .` → 先 `pip install dierdanao` 再回退 `-e .`（AIINSTALL-012） |
| 需求编号更新 | 新增 AIINSTALL-004~007、AIINSTALL-012，其余编号重新编序 |
| 异常速查表 | 新增 PyPI 安装失败的异常映射 |
| 命令速查表 | 新增 Python 版本检查、PyPI 安装、Embedding init 条目 |
