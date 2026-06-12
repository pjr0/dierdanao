文档版本: v2.0
目标用户: OpenCode（作为 AI 调度中心）
核心定位: 一个独立、通用、可迁移的本地向量记忆系统，为"第二大脑"提供持久化语义记忆能力

---

1. 项目概述

1.1 使命定义

open-mem 是一个平台无关的本地记忆引擎。它不依赖任何特定 AI 框架，仅通过标准 CLI 接口暴露能力，可被 OpenCode、LangChain、Harms 或任何能执行 Shell 命令的工具调用。

1.2 核心目标

· 本地优先：所有数据 100% 存储在用户设备上，无云端依赖
· 语义记忆：基于向量嵌入实现语义级存储与检索，而非关键词匹配
· 自动组织：内置记忆压缩、去重合并、时间衰减等智能管理能力
· 即时迁移：采用 FAISS 标准格式存储索引，可被任何支持 FAISS 的工具直接读取

1.3 与 OpenCode 的关系

open-mem 是 OpenCode 的"记忆后端"。OpenCode 通过 CLI 命令调用 open-mem 的增删查改能力，并通过 Skill 文件封装为可复用的记忆操作。open-mem 本身不感知 OpenCode 的存在，它只是一个标准的命令行工具。

---

2. 技术选型

组件 选型 理由
向量索引 FAISS IndexIDMap + IndexFlatIP Meta 官方维护，十亿级性能，标准化文件格式，生态最广
元数据存储 SQLite 零配置、轻量嵌入式、与 FAISS 索引天然互补
Embedding 模型 本地部署，默认 llama.cpp (localhost:8080) 通过环境变量 OPENMEM_EMBEDDING_MODEL 切换，支持任何 OpenAI 兼容接口，默认使用本地 1024 维 embedding 服务
编程语言 Python 3.10+ 生态最丰富，FAISS 的 Python 绑定最成熟
CLI 框架 typer 原生支持类型提示，自动生成帮助文档，适合 AI 调用
依赖管理 pip + pyproject.toml 标准 Python 打包方式，安装简便

---

3. 核心功能规格

3.1 记忆 CRUD 操作

3.1.1 添加记忆 add

· 功能: 将一段文本转换为向量并持久化存储
· 输入: 文本内容 content (string)，可选元数据 metadata (dict)
· 输出: 记忆 ID (string)
· 行为:
  1. 对 content 进行 Embedding，生成向量
  2. 将向量写入 FAISS 索引
  3. 将原始文本、元数据写入 SQLite
  4. 返回唯一记忆 ID

3.1.2 语义搜索 search

· 功能: 根据查询文本，返回语义最相似的前 K 条记忆
· 输入: 查询文本 query (string)，返回数量 top_k (int，默认 5)
· 输出: 记忆列表，每条包含内容、元数据、相似度分数
· 行为:
  1. 对 query 进行 Embedding
  2. 在 FAISS 索引中执行内积搜索
  3. 根据返回的 ID 从 SQLite 检索完整数据
  4. 按相似度降序返回

3.1.3 删除记忆 delete

· 功能: 根据记忆 ID 删除指定记忆
· 输入: 记忆 ID id (string)
· 输出: 操作状态 (success / not_found)
· 行为:
  1. 从 FAISS 索引中移除向量
  2. 从 SQLite 中删除对应行
  3. 返回操作结果

3.1.4 更新记忆 update

· 功能: 更新指定记忆的内容，重新生成向量
· 输入: 记忆 ID id (string)，新内容 content (string)
· 输出: 操作状态 (success / not_found)
· 行为:
  1. 从 FAISS 索引中移除旧向量
  2. 对新内容进行 Embedding
  3. 将新向量写入 FAISS 索引
  4. 更新 SQLite 中的原始文本

3.1.5 重建索引 reindex

· 功能: 从 SQLite 数据库中的全部记忆重建 FAISS 向量索引
· 输入: 无
· 输出: 操作状态、重建记忆数、向量维度
· 触发条件: 用户手动调用 open-mem reindex
· 行为:
  1. 从 SQLite 查询全部记忆，按 faiss_id 排序
  2. 创建一个新的空白 FAISS IndexIDMap
  3. 遍历每条记忆，重新生成嵌入向量并写入新索引
  4. 将 faiss_id 重映射为连续编号（0, 1, 2, ...），消除空洞
  5. 更新 SQLite 中每条记忆的 faiss_id 字段
  6. 覆盖保存 FAISS 索引文件
· 使用场景:
  · Embedding 服务在 add 过程中崩溃，导致 FAISS 与 SQLite 不一致
  · FAISS 索引文件损坏但 SQLite 数据完好
  · 需要清理 faiss_id 空洞

3.2 智能记忆管理

3.2.1 自动压缩 compress

· 功能: 当某主题的记忆数量超过阈值时，从原始记忆中提取最代表性的一条作为压缩结果（无 LLM 调用，完全本地）
· 触发条件: 用户手动调用 open-mem compress --topic <主题>
· 行为:
  1. 搜索指定主题下语义最相关的记忆（top-K，K 由阈值决定）
  2. 分层过滤：
     · protected 记忆（compressible=false）→ 不参与合并、不被删除，保留为上下文参考
     · 已压缩记忆（is_compressed=true）→ 不再次压缩
     · raw 未压缩记忆 → 进入压缩流程
  3. 从候选未压缩记忆中，选取与主题语义最相似的一条（质心最近邻）作为代表
  4. 代表记忆的 metadata 中记录 provenance（压缩来源 ID 列表、深度、主题、原始数量）
  5. 删除被压缩的原始记忆（可选，通过 --keep-originals 控制）
· 阈值配置: 通过环境变量 OPENMEM_COMPRESSION_THRESHOLD 设置，默认 50 条

3.2.2 去重合并 deduplicate

· 功能: 在添加新记忆前，自动检查是否与已有记忆高度重复
· 触发条件: 在执行 add 命令时自动触发（可通过 --no-dedup 跳过）
· 行为:
  1. 对新内容执行语义搜索，获取 top-3 相似记忆
  2. 若最高相似度超过阈值（环境变量 OPENMEM_DEDUP_THRESHOLD，默认 0.92）：
     · 合并模式: 保留内容更长的版本（保留更多信息）
     · 跳过模式: 直接拒绝添加，返回已有记忆 ID
  3. 若低于阈值，正常添加
· 合并策略: 通过环境变量 OPENMEM_DEDUP_STRATEGY 设置，可选 merge 或 skip

3.2.3 时间衰减 decay

· 功能: 在搜索时根据记忆的创建/更新时间调整相似度分数
· 行为:
  · 越新的记忆获得越高的时间加权
  · 衰减公式: final_score = similarity_score × (1 + α × e^(-β × age_in_days))
  · α 和 β 通过环境变量 OPENMEM_DECAY_ALPHA 和 OPENMEM_DECAY_BETA 配置
· 启用: 通过环境变量 OPENMEM_ENABLE_TIME_DECAY=true 开启

---

4. CLI 接口定义

4.1 命令总览

命令 用途 示例
open-mem add 添加新记忆 open-mem add "微服务架构采用独立数据库" --meta '{"source":"obsidian/note123"}'
open-mem search 语义搜索 open-mem search "分布式事务处理" --top-k 5
open-mem delete 删除记忆 open-mem delete --id mem_abc123
open-mem update 更新记忆 open-mem update --id mem_abc123 --content "新内容"
open-mem compress 压缩记忆 open-mem compress --topic "微服务" --keep-originals
open-mem list 列出记忆 open-mem list --recent 10
open-mem stats 统计信息 open-mem stats
open-mem inspect 查看记忆压缩溯源 open-mem inspect --id mem_abc123
open-mem reindex 重建 FAISS 索引（修复同步） open-mem reindex
open-mem init 初始化引擎 open-mem init

4.2 通用参数

参数 说明 默认值
--data-dir 数据存储目录 .open-mem/（项目级，自动检测）；~/.open-mem/data/（用户级全局回退）
--config 配置文件路径 ~/.open-mem/config.yaml（用户级，全局共享）
--json 以 JSON 格式输出结果 false
--verbose 启用详细日志输出 false；设为 true 时日志级别从 WARNING 降为 DEBUG

4.3 输出格式

所有命令支持两种输出模式：

人类可读模式（默认）:

```
✓ 记忆已添加 (ID: mem_abc123)
  内容: 微服务架构采用独立数据库模式
  相似度: -
```

JSON 模式 (--json):

```json
{
  "status": "success",
  "memory_id": "mem_abc123",
  "content": "微服务架构采用独立数据库模式",
  "metadata": {"source": "obsidian/note123"},
  "timestamp": "2026-05-15T10:30:00Z"
}
```

---

5. 数据持久化规格

5.1 目录结构

open-mem 支持两种存储布局：

**项目级模式（推荐，opencode 入口项目根目录）**

```
<project-root>/
├── .open-mem/               # 数据目录（自动检测）
│   ├── faiss.index          # FAISS 向量索引文件
│   ├── metadata.db          # SQLite 元数据数据库
│   └── logs/
│       └── open-mem.log     # 运行日志（RotatingFileHandler, 3×1MB）
├── .opencode/               # opencode 配置（独立目录）
└── ...
```

**用户级全局模式（默认回退）**

```
~/.open-mem/
├── data/
│   ├── faiss.index          # FAISS 向量索引文件
│   ├── metadata.db          # SQLite 元数据数据库
│   └── logs/
│       └── open-mem.log     # 运行日志
├── config.yaml              # 用户配置文件
```

5.2 SQLite 表结构

表: memories

```sql
CREATE TABLE memories (
    id          TEXT PRIMARY KEY,          -- 唯一记忆 ID，格式: mem_<uuid4>
    content     TEXT NOT NULL,             -- 原始文本内容
    metadata    TEXT DEFAULT '{}',         -- JSON 格式的用户自定义元数据
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    faiss_id    INTEGER NOT NULL,          -- 对应 FAISS 索引中的位置
    is_compressed BOOLEAN DEFAULT 0       -- 是否为压缩后的记忆
);
```

表: compression_log

```sql
CREATE TABLE compression_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    topic       TEXT,                      -- 压缩主题
    source_ids  TEXT,                      -- 被压缩的原始记忆 ID 列表 (JSON)
    result_id   TEXT,                      -- 压缩后新记忆的 ID
    depth       INTEGER DEFAULT 1,         -- 压缩层级深度（1=原始记忆→摘要, 2=摘要再次压缩...）
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

5.3 FAISS 索引配置

· 索引类型: IndexIDMap(IndexFlatIP(dimension))
· 距离度量: 内积 (Inner Product)
· 向量维度: 由 Embedding 模型决定（默认 1024 for 本地 llama.cpp embedding）
· 文件格式: FAISS 原生二进制格式 (.index)

---

6. 环境变量与配置

6.1 环境变量

变量名 说明 默认值
OPENMEM_DATA_DIR 数据存储目录 .open-mem/（项目级）；~/.open-mem/data/（全局回退）
OPENMEM_VERBOSE 启用详细日志 true/false 继承 --verbose CLI 参数
OPENMEM_EMBEDDING_MODEL Embedding 模型名称 default（本地模型自动忽略）
OPENMEM_EMBEDDING_API_KEY API 密钥 无需 API 密钥（仅用于兼容）
OPENMEM_EMBEDDING_BASE_URL API 地址 http://localhost:8080/v1
OPENMEM_COMPRESSION_THRESHOLD 触发压缩的记忆数量阈值 50
OPENMEM_DEDUP_THRESHOLD 去重相似度阈值 (0-1) 0.92
OPENMEM_DEDUP_STRATEGY 去重策略 (merge | skip) merge
OPENMEM_ENABLE_TIME_DECAY 启用时间衰减 false
OPENMEM_DECAY_ALPHA 时间衰减 α 参数 0.3
OPENMEM_DECAY_BETA 时间衰减 β 参数 0.02

6.2 配置文件 (config.yaml)

```yaml
# 项目级配置（推荐，放在 <project-root>/.open-mem/config.yaml）
# 或用户级全局配置 ~/.open-mem/config.yaml
data_dir: ".open-mem"

#  -- 以下为可选配置 --
# embedding:
#   model: "default"
#   api_key: "sk-noop"
#   base_url: "http://localhost:8080/v1"
# memory:
#   compression_threshold: 50
#   dedup_threshold: 0.92
#   dedup_strategy: skip
# time_decay:
#   enabled: false
#   alpha: 0.3
#   beta: 0.02
```

---

7. OpenCode Skill 集成

7.1 Skill 文件规格

以下是一份标准的 OpenCode Skill 文件，用于包装 open-mem CLI：

```markdown
---
name: open-mem
description: 通过 open-mem CLI 与本地 FAISS 记忆引擎交互
version: 1.0.0
---

# open-mem Skill

## 前置条件
确保 `open-mem` CLI 已安装（`pip install open-mem`），且环境变量已正确配置。

## 命令映射

### 添加记忆
- 命令: `open-mem add "<content>" --meta '<metadata_json>' --json`
- 返回: JSON 格式的成功/失败信息

### 搜索记忆
- 命令: `open-mem search "<query>" --top-k <top_k> --json`
- 返回: JSON 格式的记忆列表

### 列出最近记忆
- 命令: `open-mem list --recent <count> --json`

### 压缩记忆
- 命令: `open-mem compress --topic "<topic>" --json`

## 使用示例
当用户说"记住 XXX"时，调用:
`command("open-mem add 'XXX' --meta '{\"source\":\"chat\"}' --json")`

当用户说"我之前有没有提过 YYY"时，调用:
`command("open-mem search 'YYY' --top-k 5 --json")`
```

7.2 在 OpenCode 中的注册方式

将上述 SKILL.md 文件放置于项目目录 .opencode/skills/open-mem/SKILL.md，OpenCode 启动时会自动加载。

---

8. 测试要求

8.1 单元测试覆盖

测试模块 测试内容 覆盖率要求
test_crud.py add, search, delete, update 的基本功能 100%
test_compression.py 自动压缩逻辑，包括分层过滤、质心选择、provenance 记录 90%
test_deduplication.py 去重合并，包括 merge 和 skip 两种策略 90%
test_decay.py 时间衰减的数学正确性 100%
test_persistence.py FAISS 索引和 SQLite 的持久化与恢复 100%
test_cli.py 所有 CLI 命令的参数解析与输出格式 95%

8.2 集成测试场景

1. 完整生命周期: 添加 → 搜索 → 更新 → 删除，验证每一步的一致性
2. 大规模数据: 添加 10000 条记忆后，搜索性能不下降超过 10%
3. 多进程安全: 同时运行两个 open-mem 进程，不出现数据损坏
4. 跨平台: 在 macOS、Linux、Windows (WSL2) 上通过全部测试

---

9. 交付物清单

文件 说明
memory_engine.py 核心引擎类，封装 FAISS 和 SQLite 的所有操作
cli.py 命令行接口，基于 typer 实现
config.py 配置管理，读取环境变量和 config.yaml
pyproject.toml 项目元数据与依赖声明
requirements.txt 精确的依赖版本锁定
SKILL.md OpenCode Skill 文件模板
tests/ 完整的单元测试和集成测试
README.md 安装指南、快速开始、CLI 参考
LICENSE MIT 许可证

---

10. 验收标准

以下条件全部满足，视为开发完成：

· 所有 CLI 命令可按 SPEC 定义的格式正常执行
· FAISS 索引文件可被标准 faiss.read_index() 直接读取
· SQLite 数据库可通过任何 SQLite 客户端查看
· 单元测试覆盖率 ≥ 90%
· 在 macOS / Linux / Windows WSL2 上通过全部集成测试
· OpenCode Skill 文件可被 OpenCode 正确加载并成功调用所有命令
· 不依赖任何 OpenCode 专有 API，可通过纯 Shell 调用

---
> **测试覆盖差距（2026-06-12 审核）**
>
> 以下为当前测试未覆盖的重要边界场景，建议优先补充：
>
> | 优先级 | 缺口 | 说明 |
> |--------|------|------|
> | P0 | `reindex` 命令零测试覆盖 | 引擎层 + CLI 层均无测试。spec 3.1.5 定义的核心修复功能 |
> | P0 | `test_persistence.py` 缺失 | spec 8.1 明确列出，FAISS 损坏恢复、SQLite 恢复均未测 |
> | P1 | CLI: `compress`, `inspect`, `reindex` 无 CLI 测试 | 只在引擎层有测试，未验证 CLI 参数解析和输出格式 |
> | P1 | CLI: `--verbose`, `--config` 参数未测试 | 这两个通用参数在所有命令上均无测试 |
> | P2 | 集成测试（spec 8.2）全部缺失 | 生命周期、大规模数据、多进程安全 |
> | P2 | 压缩质心选择正确性未验证 | 未验证选中条目是否是质心最近邻 |
> | P2 | 去重默认阈值 0.92 未在测试中使用 | 所有测试使用自定义阈值 |
> | P2 | 阈值 `OPENMEM_COMPRESSION_THRESHOLD` 未测试 | 不同阈值行为未验证 |
>
