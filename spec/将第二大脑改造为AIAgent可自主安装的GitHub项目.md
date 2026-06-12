# 任务：将"第二大脑"改造为 AI Agent 可自主安装的 GitHub 项目

## 一、项目背景

我有一个名为"第二大脑"的个人知识管理系统，当前代码库位于 `/www/sb`。

它由以下模块组成：

| 模块 | 功能 | 独立 CLI |
|------|------|----------|
| `open-mem` | 本地向量记忆引擎（FAISS + SQLite） | `open-mem` |
| `open-mem-client` | Python 类型安全客户端，封装 open-mem CLI 调用 | （库，无 CLI） |
| `open-mem-doctor` | 健康诊断：14 项检查（引擎 + 工具链） | `open-mem-doctor` |
| `knowledge-linker` | 语义关联查询 | `knowledge-linker` |
| `gap-detector` | 知识空白扫描 | `gap-detector` |
| `contradiction-finder` | 矛盾检测 | `contradiction-finder` |
| `knowledge-synthesis` | 知识合成 | `knowledge-synthesis` |
| `hypothesis-generator` | 假设生成 | `hypothesis-generator` |

当前项目存在两个主要问题：

**问题 1：结构不统一**
- 各模块是独立的 Python 包，分散在 `src/*/` 下
- 没有统一的顶层包来管理它们
- 用户需要手动进入每个目录执行 `pip install -e .`

**问题 2：安装过程需要大量手动步骤**
- 用户需要手动复制多个 `SKILL.md` 文件到不同 AI 工具的 skill 目录
- 没有统一的安装脚本或 Makefile
- AI Agent（如 OpenCode、Claude Code、Pi 等）无法自主完成安装

## 二、改造目标

将现有代码库 `/www/sb` 改造为一个 **AI Agent 友好的 GitHub 项目**，实现：

1. 用户在 GitHub 上看到项目后，只需复制 README 中的一段提示词，粘贴到 OpenCode / Claude Code / Pi 等 AI 工具中
2. AI Agent 即可自主完成：克隆仓库 → 安装依赖 → 初始化引擎 → 部署技能 → 验证安装
3. 整个过程无需用户手动执行任何命令

## 三、改造要求

### 3.1 目标项目结构

```
dierdanao/
├── pyproject.toml                    # 统一的项目配置和依赖管理
├── README.md                         # 包含 AI 安装提示词
├── install.sh                        # 一键安装脚本（AI 友好）
├── src/
│   └── dierdanao/
│       ├── __init__.py               # 定义 __version__
│       ├── cli/
│       │   ├── __init__.py
│       │   └── main.py              # dierdanao 统一 CLI 入口（init 命令）
│       ├── open_mem/                 # 原 open-mem 模块（来自 src/open-mem/src/open_mem/）
│       │   ├── __init__.py
│       │   ├── memory_engine.py
│       │   ├── embedding.py
│       │   ├── config.py
│       │   └── cli.py
│       ├── open_mem_client/          # 原 open-mem-client 模块
│       │   ├── __init__.py
│       │   ├── client.py
│       │   ├── exceptions.py
│       │   └── models.py
│       ├── open_mem_doctor/          # 原 open-mem-doctor 模块
│       │   ├── __init__.py
│       │   ├── checks.py
│       │   ├── cli.py
│       │   └── models.py
│       ├── knowledge_linker/         # 原 knowledge-linker 模块
│       │   ├── __init__.py
│       │   └── cli.py
│       ├── gap_detector/             # 原 gap-detector 模块
│       │   ├── __init__.py
│       │   ├── clustering.py
│       │   ├── gap_finder.py
│       │   └── cli.py
│       ├── contradiction_finder/     # 原 contradiction-finder 模块
│       │   ├── __init__.py
│       │   ├── models.py
│       │   ├── dictionary.py
│       │   ├── contradiction.py
│       │   └── cli.py
│       ├── knowledge_synthesis/      # 原 knowledge-synthesis 模块
│       │   ├── __init__.py
│       │   ├── synthesis.py
│       │   └── cli.py
│       └── hypothesis_generator/     # 原 hypothesis-generator 模块
│           ├── __init__.py
│           ├── engine.py
│           ├── rules.py
│           └── cli.py
├── skills/                           # SKILL.md 文件（作为包数据内置在 dierdanao 包中）
│   ├── contradiction-finder/
│   │   └── SKILL.md
│   ├── gap-detector/
│   │   └── SKILL.md
│   ├── hypothesis-generator/
│   │   └── SKILL.md
│   ├── knowledge-linker/
│   │   └── SKILL.md
│   ├── knowledge-synthesis/
│   │   └── SKILL.md
│   ├── open-mem/
│   │   └── SKILL.md
│   └── open-mem-doctor/
│       └── SKILL.md
└── tests/                            # 统一测试目录
    ├── test_open_mem/
    ├── test_open_mem_client/
    ├── test_open_mem_doctor/
    ├── test_knowledge_linker/
    ├── test_gap_detector/
    ├── test_contradiction_finder/
    ├── test_knowledge_synthesis/
    └── test_hypothesis_generator/
```

### 3.2 关键设计要求

#### A. 统一的 pyproject.toml

- 将所有模块的依赖合并到一个 `pyproject.toml` 中
- 保留所有原有 CLI 命令作为 `[project.scripts]` 入口点
- 新增 `dierdanao` 统一命令
- 明确 Python 版本要求（>=3.10）
- SKILL.md 文件通过 `[tool.setuptools.package-data]` 声明为包数据

合并后的依赖（去重后）：

| 依赖 | 版本要求 | 来源模块 |
|---|---|---|
| faiss-cpu | >=1.13 | open-mem, open-mem-doctor |
| numpy | >=2.0 | open-mem, gap-detector, hypothesis-generator |
| typer | >=0.12 | 除 open-mem-client 外全部 |
| pyyaml | >=6.0 | open-mem |
| requests | >=2.31 | open-mem, open-mem-doctor |
| tenacity | >=8.0 | open-mem, open-mem-client |
| scikit-learn | >=1.3.0 | contradiction-finder, gap-detector, hypothesis-generator, knowledge-synthesis |

不再需要的外部依赖：~~open-mem-client~~（已成为包内子模块）

所有 CLI 入口点：

```toml
[project.scripts]
open-mem = "dierdanao.open_mem.cli:app"
open-mem-doctor = "dierdanao.open_mem_doctor.cli:app"
contradiction-finder = "dierdanao.contradiction_finder.cli:app"
gap-detector = "dierdanao.gap_detector.cli:app"
hypothesis-generator = "dierdanao.hypothesis_generator.cli:app"
knowledge-linker = "dierdanao.knowledge_linker.cli:app"
knowledge-synthesis = "dierdanao.knowledge_synthesis.cli:app"
dierdanao = "dierdanao.cli.main:app"
```

#### B. 保留所有原有 CLI 命令

即使代码移到了统一包中，以下命令仍必须可用：

- `open-mem`（含所有子命令：add, search, delete, update, list, compress, stats, init, inspect, reindex）
- `open-mem-doctor`（含子命令：main 以及 --output, --checks 等选项）
- `contradiction-finder`（含 --output, --similarity-threshold 等选项）
- `gap-detector`（含 --output, --clusters 等选项）
- `hypothesis-generator`（含 --topic, --rules, --output 等选项）
- `knowledge-linker`（含 --output, --top-k 等选项）
- `knowledge-synthesis`（含 --topic, --output 等选项）

#### C. 新增 dierdanao 统一命令

`dierdanao init` 用于将 SKILL.md 文件部署到各 AI Coding Agent 的 skill 目录。

```bash
# 安装到所有工具的项目级目录
dierdanao init

# 安装到所有工具的全局目录
dierdanao init --global

# 安装到指定工具的当前项目目录
dierdanao init --tool opencode
dierdanao init --tool claude-code
dierdanao init --tool pi

# 覆盖已有同名文件
dierdanao init --force
```

支持的工具和路径：

| 工具 | 项目级路径 | 全局路径 |
|---|---|---|
| OpenCode | `.opencode/skills/<name>/SKILL.md` | `~/.config/opencode/skills/<name>/SKILL.md` |
| Claude Code | `.claude/skills/<name>/SKILL.md` | `~/.claude/skills/<name>/SKILL.md` |
| Pi | `.pi/skills/<name>/SKILL.md` | `~/.pi/agent/skills/<name>/SKILL.md` |

SKILL.md 通过 `importlib.resources` 从已安装的 `dierdanao` 包中读取，不依赖仓库文件系统路径。

`init` 命令的行为：

1. 确定目标范围（--global 或 项目级）和工具（--tool 或全部）
2. 遍历 `skills/` 目录下的所有 SKILL.md
3. 自动化创建目标目录（如 `.claude/skills/open-mem/`）
4. 复制文件，默认跳过已有，--force 时覆盖
5. 输出每项部署结果

#### C2. dierdanao uninstall 命令

`dierdanao uninstall` 是 `init` 的逆操作，移除已部署的 SKILL.md 文件。

```bash
# 移除所有工具的 skill 文件（项目级）
dierdanao uninstall

# 移除所有工具的 skill 文件（全局级）
dierdanao uninstall --global

# 只移除指定工具的 skill
dierdanao uninstall --tool claude-code

# 移除 skill 的同时删除记忆数据
dierdanao uninstall --purge-data

# 完全移除（skill + 数据 + 提示 pip uninstall）
dierdanao uninstall --all
```

`uninstall` 命令的行为：

1. 确定目标范围和工具（逻辑同 `init`，复用 `TOOL_PATHS`）
2. 遍历 `skills/` 目录，删除各工具路径下对应的 skill 目录
3. 如果 skill 目录已不存在，跳过（不报错）
4. 输出每项移除结果（已移除/不存在）
5. `--purge-data` 时删除 `.open-mem/` 数据目录
6. `--all` 时执行 purge-data + 打印 `pip uninstall dierdanao -y` 提示

#### D. install.sh 安装脚本

脚本必须：

1. 检查 Python 版本（>=3.10）
2. 安装项目：`pip install -e .`
3. 检查并提示 Embedding API 配置（通过环境变量或创建 `.env`）
4. 如果环境变量已配置，运行 `open-mem init` 初始化引擎
5. 输出完成提示：告诉用户可以让 AI Agent 运行 `dierdanao init` 来部署 SKILL.md
6. 使用 `set -e` 确保出错即停
7. 每一步失败时给出清晰的错误提示和解决建议

#### E. README.md 中的 AI 安装提示词

提示词必须做到：

1. 明确告诉 AI Agent 要执行的完整步骤
2. 包含 git clone、install.sh 执行、dierdanao init
3. 包含安装后验证步骤（运行 `open-mem-doctor --output json` 验证）
4. 告诉 AI 要自动判断自己是什么工具来部署 skill
5. 告诉 AI 遇到权限或其他常见错误时如何处理
6. 语言清晰，不产生歧义

提示词中关于"判断工具"的语义：

```
如果用户没有指定目标工具（只说"帮我安装"）：
  → 判断你自己是哪一个 AI Coding Agent（Claude Code / OpenCode / Pi），然后安装到自身

如果用户指定了目标工具（说"帮我安装到 Pi"）：
  → 忽略自身身份，安装到用户指定的工具
```

#### F. 代码迁移规则

- 从 `/www/sb` 读取现有代码
- 保持所有模块的内部 API 不变
- 保持所有测试用例不变
- 更新所有模块内部的 import 路径以适应新的包结构：

| 原导入 | 修改为 |
|---|---|
| `from open_mem_client import OpenMemClient` | `from dierdanao.open_mem_client import OpenMemClient` |
| `from open_mem_client.models import Memory` | `from dierdanao.open_mem_client.models import Memory` |
| `from open_mem_client.exceptions import *` | `from dierdanao.open_mem_client.exceptions import *` |

- 更新 `open-mem-doctor/checks.py`：
  - **移除**所有硬编码路径（`/www/sb/src`）
  - **改为**通过 `importlib.metadata.version("dierdanao")` 获取版本号
  - S01-S05 检查改为：CLI 可用性 + `from dierdanao import <module>` 可导入性，不再比对源码版本
- 不要修改任何业务逻辑

### 3.3 不需要做的事情

- 不需要修改 open-mem 的 FAISS 索引或 SQLite 数据库结构
- 不需要修改任何技能的分析逻辑
- 不需要新增功能
- 不需要修改测试用例的断言内容（只需调整 import 路径）

## 四、执行步骤

请按以下顺序逐步完成：

1. **分析现有代码结构**（已完成）
   - 读取 `/www/sb` 目录树
   - 理解每个模块的依赖关系和 CLI 入口
   - 理解每个模块的 SKILL.md 格式

2. **创建新项目目录**
   - 在 `/www/dierdanao/` 创建新项目结构
   - 参考 3.1 节的目标项目结构
   - 不要覆盖或修改 `/www/sb/` 中的任何文件

3. **迁移代码**
   - 将各模块代码复制到 `src/dierdanao/` 对应子目录
   - 注意 open-mem 使用 src 布局（源文件在 `src/open-mem/src/open_mem/`）
   - 更新所有 import 路径（参考 3.2.F 节）
   - 保持原有文件结构
   - 将 SKILL.md 复制到 `skills/` 目录

4. **编写 pyproject.toml**
   - 合并所有依赖（参考 3.2.A 节）
   - 注册所有 CLI 入口点（7 个原有 + 1 个新增）
   - 注册 SKILL.md 为包数据

5. **编写 dierdanao/cli/main.py**
   - 实现 `init` 命令，支持 --global、--tool、--force 参数
   - 包含 OpenCode / Claude Code / Pi 的路径映射
   - 使用 `importlib.resources` 读取 SKILL.md 内容

6. **更新 open-mem-doctor/checks.py**
   - 移除硬编码路径
   - 改为通过 `importlib.metadata.version("dierdanao")` 获取版本号
   - 调整 S01-S05 检查逻辑适配新包结构

7. **编写 install.sh**
   - 按 3.2.D 节要求实现

8. **编写 README.md**
   - 包含项目说明和 AI 安装提示词
   - 提示词包含自动判断工具身份的语义

9. **验证**
   - 在新项目目录执行 `pip install -e .`
   - 验证所有原有 CLI 命令可用
   - 验证 `dierdanao init` 正确部署技能文件到各工具目录
   - 运行测试确保无回归

## 五、输出要求

完成后请汇报：

1. 创建了哪些文件
2. 每个原有 CLI 命令是否验证可用
3. `dierdanao init` 是否正常工作（列出支持的三种工具路径）
4. 是否有任何测试失败
5. 用户使用提示词是否可以顺利完成安装
