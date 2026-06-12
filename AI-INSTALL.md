# AI Agent 自主安装 dierdanao

你正在为用户安装 [dierdanao](https://gitee.com/pjr0/dierdanao) —— 一个完全本地运行的个人知识引擎。它将让你拥有持久记忆，随时检索、关联、洞察。

严格按以下步骤执行。每一步完成后报告 `[OK]` 或 `[FAIL]` + 原因。遇到失败时查阅文末的**异常速查表**。

---

## Phase 0: 开始前确认 3 件事

在动手之前，先和用户确认以下信息。用户不回答时使用默认值。

### 0.1 安装范围

> "安装到当前项目目录还是全局？"

- **当前项目**（默认）—— 技能部署到当前项目的 `.claude/skills/`（或 `.opencode/`、`.pi/`），记忆数据存储在项目下的 `.open-mem/`
- **全局** —— 技能部署到用户级目录（`~/.claude/skills/` 等），记忆数据存储在 `~/.open-mem/data/`

### 0.2 检测 AI 工具身份

自动判断自己是什么 AI 工具。检查你的系统信息或可访问的文件路径：

- 能看到 `.claude/` 相关特征 → 你是 **Claude Code** (`claude-code`)
- 能看到 `.opencode/` 相关特征 → 你是 **OpenCode** (`opencode`)
- 能看到 `.pi/` 相关特征 → 你是 **Pi** (`pi`)

如果无法确定，询问用户：

> "我看到你用的是哪个 AI 工具？(Claude Code / OpenCode / Pi)"

### 0.3 Embedding 服务地址

> "你的 Embedding 服务地址是什么？"

用户不回答则默认 `http://localhost:8080/v1`。记录此值，稍后通过环境变量 `OPENMEM_EMBEDDING_BASE_URL` 传入。

---

## Phase 1: 获取代码并安装依赖

```bash
# 1. 清理旧临时目录（如果存在）
rm -rf /tmp/dierdanao-install

# 2. 克隆仓库
git clone https://gitee.com/pjr0/dierdanao.git /tmp/dierdanao-install
```

git clone 失败时，尝试 GitHub 镜像：
```bash
git clone https://github.com/pjr0/dierdanao.git /tmp/dierdanao-install
```

```bash
# 3. 进入目录并执行安装脚本
cd /tmp/dierdanao-install && bash install.sh
```

**监控 install.sh 输出：**
- 每行以 `[CHECK]` / `[STEP]` / `[PASS]` / `[FAIL]` / `[WARN]` 开头
- 看到 `[FAIL]` → 记录症状，跳到文末速查表
- 看到 `[WARN]` → 继续，但记住警告内容
- 脚本以非零退出码结束时 → 捕获最后 20 行输出，查速查表

如果 install.sh 提示需要设置环境变量，在后续命令前 export：
```bash
export OPENMEM_EMBEDDING_BASE_URL=<Phase 0.3 确认的地址>
export OPENMEM_EMBEDDING_API_KEY=sk-noop
```

---

## Phase 2: 部署技能

根据 Phase 0 的确认结果执行：

```bash
# 项目级安装（默认）
dierdanao init --tool <claude-code|opencode|pi>

# 全局安装
dierdanao init --global --tool <claude-code|opencode|pi>

# 如果 Phase 0 未指定工具，部署到所有工具
dierdanao init
```

执行后，**必须验证技能文件确实写入到了目标路径**：

| 工具 | 项目级路径 | 全局路径 |
|------|-----------|---------|
| Claude Code | `.claude/skills/open-mem/SKILL.md` | `~/.claude/skills/open-mem/SKILL.md` |
| OpenCode | `.opencode/skills/open-mem/SKILL.md` | `~/.config/opencode/skills/open-mem/SKILL.md` |
| Pi | `.pi/skills/open-mem/SKILL.md` | `~/.pi/agent/skills/open-mem/SKILL.md` |

如果文件没有出现在预期位置，检查 `dierdanao init` 的输出，或尝试加 `--force` 覆盖已有文件。

---

## Phase 3: 验证安装

```bash
open-mem-doctor --output json
```

解析返回的 JSON：

```json
{
  "overall_status": "healthy",
  "checks": [...]
}
```

- `overall_status` 为 `"healthy"` → 安装成功，继续 Phase 4
- `overall_status` 为 `"unhealthy"` → 逐项查看失败的检查，查速查表
- `overall_status` 为 `"degraded"` → 部分功能可用，非关键检查失败，可继续

向用户报告：**X 项通过，Y 项警告，Z 项失败。**

---

## Phase 4: 收尾

```bash
# 删除临时仓库
rm -rf /tmp/dierdanao-install
```

向用户报告最终结果：

> "dierdanao 安装完成！你现在可以开始使用 open-mem 记忆引擎了。试试对我说：'帮我把刚才讨论的内容记下来'。"

---

## 异常速查表

| 症状 | 可能原因 | 行动 |
|------|---------|------|
| `git clone` 失败（网络错误） | Gitee 不可达 | 尝试 GitHub 镜像：`git clone https://github.com/pjr0/dierdanao.git /tmp/dierdanao-install` |
| `git clone` 失败（已存在） | 上次安装残留 | `rm -rf /tmp/dierdanao-install` 后重试 |
| `pip install` 失败（权限） | 用户 pip 需要特殊权限 | 尝试 `pip install --user -e .`，或提示用户加 `sudo` |
| `pip install` 失败（Python 版本） | Python < 3.10 | 检查 `python3 --version`，提示用户安装 Python >= 3.10 |
| `pip install` 失败（依赖冲突） | 已有包版本不兼容 | 建议使用虚拟环境：`python3 -m venv /tmp/dierdanao-venv && source /tmp/dierdanao-venv/bin/activate` |
| `open-mem init` 失败 | Embedding 服务不可达 | 检查 `OPENMEM_EMBEDDING_BASE_URL` 是否正确，确认 Embedding 服务在运行 |
| `dierdanao` 命令找不到 | PATH 未刷新 | 执行 `hash -r`（bash/zsh）或 `rehash`（fish），或用 `python3 -m dierdanao` 代替 |
| `import faiss` 失败 | 缺少系统库 | Linux: `apt install libopenblas-dev`；macOS: `brew install openblas` |
| `open-mem-doctor` 某项 FAIL | 具体看 `status` 字段 | 根据失败检查项的描述排查，常见：Embedding 不通、数据目录权限不足 |
| 安装完成后 AI 还是无法调用 skill | skill 文件路径不对 | 检查 `dierdanao init` 输出，确认文件在正确的工具 skill 目录下 |
| `/tmp/dierdanao-install` 空间不足 | /tmp 太小 | 换到有空间的目录：`git clone ... ~/dierdanao-install` |

---

## 快速参考：命令速查

| 步骤 | 命令 |
|------|------|
| 克隆 | `git clone https://gitee.com/pjr0/dierdanao.git /tmp/dierdanao-install` |
| 安装 | `cd /tmp/dierdanao-install && bash install.sh` |
| 部署技能 | `dierdanao init --tool claude-code` |
| 验证 | `open-mem-doctor --output json` |
| 清理 | `rm -rf /tmp/dierdanao-install` |
