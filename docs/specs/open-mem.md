---
name: open-mem
version: 2.0.0
status: stable
last_updated: 2026-06-13
---

# open-mem — 本地向量记忆引擎

核心定位：一个独立、通用、可迁移的本地向量记忆系统，为"第二大脑"提供持久化语义记忆能力。不依赖任何特定 AI 框架，仅通过标准 CLI 接口暴露能力，可被 OpenCode / Claude Code / Pi / LangChain / Harms 或任何能执行 Shell 命令的工具调用。

## 1. 项目概述

### 1.1 使命定义

open-mem 是 AI Agent 的"记忆后端"。Agent 通过 CLI 命令调用 open-mem 的增删查改能力。open-mem 本身不感知 Agent 的存在，它只是一个标准的命令行工具。

### 1.2 核心目标

- **本地优先**：所有数据 100% 存储在用户设备上，无云端依赖
- **语义记忆**：基于向量嵌入实现语义级存储与检索，而非关键词匹配
- **自动组织**：内置记忆压缩、去重合并、时间衰减等智能管理能力
- **即时迁移**：采用 FAISS 标准格式存储索引，可被任何支持 FAISS 的工具直接读取

### 1.3 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 向量索引 | FAISS IndexIDMap + IndexFlatIP | Meta 官方维护，十亿级性能，标准化文件格式，生态最广 |
| 元数据存储 | SQLite | 零配置、轻量嵌入式、与 FAISS 索引天然互补 |
| Embedding 模型 | 本地部署，默认 llama.cpp (localhost:8080) | 通过环境变量 OPENMEM_EMBEDDING_MODEL 切换，支持任何 OpenAI 兼容接口，默认使用本地 1024 维 embedding 服务 |
| 编程语言 | Python 3.10+ | 生态最丰富，FAISS 的 Python 绑定最成熟 |
| CLI 框架 | typer | 原生支持类型提示，自动生成帮助文档，适合 AI 调用 |
| 依赖管理 | pip + pyproject.toml | 标准 Python 打包方式，安装简便 |

---

## 2. 核心功能规格

### 2.1 记忆 CRUD 操作

#### add（添加记忆）

- **功能**: 将一段文本转换为向量并持久化存储
- **输入**: 文本内容 `content` (string)，可选元数据 `metadata` (dict)
- **输出**: 唯一记忆 ID (string)，格式 `mem_<uuid4>`
- **行为**:
  1. 对 content 进行 Embedding，生成向量
  2. 将向量写入 FAISS 索引
  3. 将原始文本、元数据写入 SQLite
  4. 返回唯一记忆 ID

#### search（语义搜索）

- **功能**: 根据查询文本，返回语义最相似的前 K 条记忆
- **输入**: 查询文本 `query` (string)，返回数量 `top_k` (int，默认 5)
- **输出**: 记忆列表，每条包含内容、元数据、相似度分数
- **行为**:
  1. 对 query 进行 Embedding
  2. 在 FAISS 索引中执行内积搜索
  3. 根据返回的 ID 从 SQLite 检索完整数据
  4. 按相似度降序返回

#### delete（删除记忆）

- **功能**: 根据记忆 ID 删除指定记忆
- **输入**: 记忆 ID `id` (string)
- **输出**: 操作状态 `(success / not_found)`
- **行为**:
  1. 从 FAISS 索引中移除向量
  2. 从 SQLite 中删除对应行
  3. 返回操作结果

#### update（更新记忆）

- **功能**: 更新指定记忆的内容，重新生成向量
- **输入**: 记忆 ID `id` (string)，新内容 `content` (string)
- **输出**: 操作状态 `(success / not_found)`
- **行为**:
  1. 从 FAISS 索引中移除旧向量
  2. 对新内容进行 Embedding
  3. 将新向量写入 FAISS 索引
  4. 更新 SQLite 中的原始文本

#### reindex（重建 FAISS 索引）

- **功能**: 从 SQLite 数据库中的全部记忆重建 FAISS 向量索引
- **输入**: 无
- **输出**: 操作状态、重建记忆数、向量维度
- **触发条件**: 用户手动调用 `open-mem reindex`
- **行为**:
  1. 从 SQLite 查询全部记忆，按 `faiss_id` 排序
  2. 创建一个新的空白 FAISS IndexIDMap
  3. 遍历每条记忆，重新生成嵌入向量并写入新索引
  4. 将 faiss_id 重映射为连续编号（0, 1, 2, ...），消除空洞
  5. 更新 SQLite 中每条记忆的 `faiss_id` 字段
  6. 覆盖保存 FAISS 索引文件
- **使用场景**:
  - Embedding 服务在 add 过程中崩溃，导致 FAISS 与 SQLite 不一致
  - FAISS 索引文件损坏但 SQLite 数据完好
  - 需要清理 faiss_id 空洞

### 2.2 智能记忆管理

#### compress（自动压缩）

- **功能**: 当某主题的记忆数量超过阈值时，从原始记忆中提取最代表性的一条作为压缩结果（无 LLM 调用，完全本地）
- **触发条件**: 用户手动调用 `open-mem compress --topic <主题>`
- **行为**:
  1. 搜索指定主题下语义最相关的记忆（top-K，K 由阈值决定）
  2. 分层过滤：
     - protected 记忆（`compressible=false`）→ 不参与合并、不被删除，保留为上下文参考
     - 已压缩记忆（`is_compressed=true`）→ 不再次压缩
     - raw 未压缩记忆 → 进入压缩流程
  3. 从候选未压缩记忆中，选取与主题语义最相似的一条（质心最近邻）作为代表
  4. 代表记忆的 metadata 中记录 provenance（压缩来源 ID 列表、深度、主题、原始数量）
  5. 删除被压缩的原始记忆（可选，通过 `--keep-originals` 控制）
- **阈值配置**: 通过环境变量 `OPENMEM_COMPRESSION_THRESHOLD` 设置，默认 50 条

#### deduplicate（去重合并）

- **功能**: 在添加新记忆前，自动检查是否与已有记忆高度重复
- **触发条件**: 在执行 `add` 命令时自动触发（可通过 `--no-dedup` 跳过）
- **行为**:
  1. 对新内容执行语义搜索，获取 top-3 相似记忆
  2. 若最高相似度超过阈值（环境变量 `OPENMEM_DEDUP_THRESHOLD`，默认 0.92）：
     - 合并模式 (merge): 保留内容更长的版本（保留更多信息）
     - 跳过模式 (skip): 直接拒绝添加，返回已有记忆 ID
  3. 若低于阈值，正常添加
- **合并策略**: 通过环境变量 `OPENMEM_DEDUP_STRATEGY` 设置，可选 `merge` 或 `skip`

#### decay（时间衰减）

- **功能**: 在搜索时根据记忆的创建/更新时间调整相似度分数
- **行为**:
  - 越新的记忆获得越高的时间加权
  - 衰减公式: `final_score = similarity_score × (1 + α × e^(-β × age_in_days))`
  - α 和 β 通过环境变量 `OPENMEM_DECAY_ALPHA` 和 `OPENMEM_DECAY_BETA` 配置
- **启用**: 通过环境变量 `OPENMEM_ENABLE_TIME_DECAY=true` 开启

---

## 3. CLI 接口定义

### 3.1 命令总览

| 命令 | 用途 | 示例 |
|------|------|------|
| `open-mem add` | 添加新记忆 | `open-mem add "微服务架构采用独立数据库" --meta '{"source":"obsidian/note123"}'` |
| `open-mem search` | 语义搜索 | `open-mem search "分布式事务处理" --top-k 5` |
| `open-mem delete` | 删除记忆 | `open-mem delete --id mem_abc123` |
| `open-mem update` | 更新记忆 | `open-mem update --id mem_abc123 --content "新内容"` |
| `open-mem compress` | 压缩记忆 | `open-mem compress --topic "微服务" --keep-originals` |
| `open-mem list` | 列出记忆 | `open-mem list --recent 10` |
| `open-mem stats` | 统计信息 | `open-mem stats` |
| `open-mem inspect` | 查看记忆压缩溯源 | `open-mem inspect --id mem_abc123` |
| `open-mem reindex` | 重建 FAISS 索引（修复同步） | `open-mem reindex` |
| `open-mem init` | 初始化引擎 | `open-mem init --write-config` |

### 3.2 通用参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--data-dir` | 数据存储目录 | `.open-mem/`（项目级，自动检测）；`~/.open-mem/data/`（用户级全局回退） |
| `--config` | 配置文件路径 | `~/.open-mem/config.yaml`（用户级，全局共享） |
| `--json` | 以 JSON 格式输出结果 | false |
| `--verbose` | 启用详细日志输出 | false；设为 true 时日志级别从 WARNING 降为 DEBUG |

### 3.3 子命令专属参数

每个子命令包含全部通用参数，外加以下专属参数：

#### add

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `content` | str (位置) | 记忆文本内容，必填 | - |
| `--meta` | str | 元数据 JSON 字符串 | `{}` |
| `--no-dedup` | flag | 跳过去重检查 | False |

#### search

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `query` | str (位置) | 查询文本，必填 | - |
| `--top-k` | int | 返回数量 | 5 |

#### delete

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--id` | str | 记忆 ID，必填 | - |

#### update

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--id` | str | 记忆 ID，必填 | - |
| `--content` | str | 新内容，必填 | - |

#### compress

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--topic` | str | 压缩主题，必填 | - |
| `--keep-originals` | flag | 保留被压缩的原始记忆 | False |

#### list

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--recent` | int | 列出最近 N 条 | 10 |

#### inspect

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--id` | str | 记忆 ID，必填 | - |

#### reindex / stats

无专属参数，仅使用通用参数。

#### init

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--write-config` | flag | 将当前 Embedding 配置写入 `~/.open-mem/config.yaml`（合并模式） | False |
| `--no-api-key` | flag | 与 `--write-config` 配合使用：跳过写入 api_key 字段，仅写入 base_url 和 model | False |

### 3.4 输出格式

所有命令支持两种输出模式：

人类可读模式（默认）：

```
✓ 记忆已添加 (ID: mem_abc123)
  内容: 微服务架构采用独立数据库模式
  相似度: -
```

JSON 模式 (`--json`):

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

## 4. 数据持久化规格

### 4.1 目录结构

**项目级模式（推荐）**

```
<project-root>/
├── .open-mem/               # 数据目录（自动检测）
│   ├── faiss.index          # FAISS 向量索引文件
│   ├── metadata.db          # SQLite 元数据数据库
│   └── logs/
│       └── open-mem.log     # 运行日志（RotatingFileHandler, 3×1MB）
├── .opencode/               # Agent 配置（独立目录）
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

### 4.2 SQLite 表结构

**表: memories**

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

**表: compression_log**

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

### 4.3 FAISS 索引配置

- 索引类型: `IndexIDMap(IndexFlatIP(dimension))`
- 距离度量: 内积 (Inner Product)
- 向量维度: 由 Embedding 模型决定（默认 1024 for 本地 llama.cpp embedding）
- 文件格式: FAISS 原生二进制格式 (.index)

---

## 5. 环境变量与配置

### 5.1 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPENMEM_DATA_DIR` | 数据存储目录 | `.open-mem/`（项目级）；`~/.open-mem/data/`（全局回退） |
| `OPENMEM_VERBOSE` | 启用详细日志 true/false | 继承 `--verbose` CLI 参数 |
| `OPENMEM_EMBEDDING_MODEL` | Embedding 模型名称 | default（本地模型自动忽略） |
| `OPENMEM_EMBEDDING_API_KEY` | API 密钥 | 无需 API 密钥（仅用于兼容） |
| `OPENMEM_EMBEDDING_BASE_URL` | API 地址 | `http://localhost:8080/v1` |
| `OPENMEM_COMPRESSION_THRESHOLD` | 触发压缩的记忆数量阈值 | 50 |
| `OPENMEM_DEDUP_THRESHOLD` | 去重相似度阈值 (0-1) | 0.92 |
| `OPENMEM_DEDUP_STRATEGY` | 去重策略 (merge \| skip) | merge |
| `OPENMEM_ENABLE_TIME_DECAY` | 启用时间衰减 | false |
| `OPENMEM_DECAY_ALPHA` | 时间衰减 α 参数 | 0.3 |
| `OPENMEM_DECAY_BETA` | 时间衰减 β 参数 | 0.02 |

### 5.2 配置文件 (config.yaml)

```yaml
# 项目级配置（推荐，放在 <project-root>/.open-mem/config.yaml）
# 或用户级全局配置 ~/.open-mem/config.yaml
data_dir: ".open-mem"

#  -- 以下为可选配置（可通过 open-mem init --write-config 自动生成）--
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

`open-mem init --write-config` 会读取当前环境变量或默认值，将 embedding 配置写入该文件。已存在的 config.yaml 以合并模式更新，仅覆盖 `embedding` 部分，其他配置保持不变。

---

## 6. AI Agent 使用指引

### 6.1 Skill 文件模板

```markdown
---
name: open-mem
description: 通过 open-mem CLI 与本地 FAISS 记忆引擎交互
version: 2.0.0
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

### 6.2 注册方式

将 SKILL.md 放置于各 AI Agent 的技能目录，Agent 启动时会自动加载。也可以通过 `dierdanao init` 自动部署。

| Agent | 项目级路径 | 全局路径 |
|-------|-----------|---------|
| OpenCode | `.opencode/skills/open-mem/SKILL.md` | `~/.config/opencode/skills/open-mem/SKILL.md` |
| Claude Code | `.claude/skills/open-mem/SKILL.md` | `~/.claude/skills/open-mem/SKILL.md` |
| Pi | `.pi/skills/open-mem/SKILL.md` | `~/.pi/agent/skills/open-mem/SKILL.md` |

### 6.3 分析指引

1. **记忆存储**：当用户表达需要被记住的内容时，调用 `open-mem add` 存储并附带 source 元数据
2. **记忆检索**：当用户询问之前讨论过的内容时，调用 `open-mem search` 语义搜索（而非关键词匹配）
3. **知识维护**：定期调用 `open-mem compress` 压缩冗余记忆，`open-mem stats` 查看库状态
4. **故障修复**：Embedding 服务崩溃后调用 `open-mem reindex` 从 SQLite 重建 FAISS 索引
5. **溯源查询**：用 `open-mem inspect --id <id>` 查看某条记忆是否来自压缩及其来源链

---

## 7. 需求清单

- **OPENMEM-001**: add 添加记忆 — 对 content Embedding → 写入 FAISS → 写入 SQLite → 返回 memory_id
- **OPENMEM-002**: search 语义搜索 — Embedding 查询 → FAISS 内积搜索 → 按 faiss_id 从 SQLite 检索完整数据 → 按相似度降序返回
- **OPENMEM-003**: delete 删除 — 从 FAISS 移除向量 → 从 SQLite 删除行 → 返回 success/not_found
- **OPENMEM-004**: update 更新 — 移除旧向量 → 新内容 Embedding → 写入 FAISS → 更新 SQLite 原始文本
- **OPENMEM-005**: list 列出最近记忆
- **OPENMEM-006**: stats 返回统计信息
- **OPENMEM-007**: compress 压缩 — 分层过滤(protected/compressed/raw) → 质心最近邻选择 → 记录 provenance → 可选删除原始
- **OPENMEM-008**: compress 跳过 protected（compressible=false）和已压缩（is_compressed=true）记忆
- **OPENMEM-009**: deduplicate — add 时自动 top-3 相似度检查，merge 策略保留更长版本，skip 策略拒绝添加
- **OPENMEM-010**: deduplicate skip 策略 — 相似度超阈值时拒绝添加并返回已有 ID；低于阈值正常添加
- **OPENMEM-011**: decay — `final_score = similarity_score × (1 + α × e^(-β × age))`，越新加权越高
- **OPENMEM-012**: inspect 查看记忆详细信息及压缩溯源
- **OPENMEM-013**: reindex — 从 SQLite 按 faiss_id 排序重建 FAISS，faiss_id 重映射为连续编号（0,1,2...），更新 SQLite faiss_id 字段，覆盖保存 .index 文件
- **OPENMEM-014**: reindex faiss_id 重映射后所有记忆可正常搜索
- **OPENMEM-015**: save/load — FAISS 索引持久化后可恢复，SQLite 可被任何客户端读取
- **OPENMEM-016**: 并发 — 互斥锁防止并发写入损坏数据
- **OPENMEM-017**: CLI compress/inspect/reindex 参数正确解析
- **OPENMEM-018**: `--json` 输出合法 JSON 含 status、memory_id、content、metadata、timestamp
- **OPENMEM-019**: `--help` 列出所有 10 个子命令
- **OPENMEM-020**: init 初始化引擎返回维度信息
- **OPENMEM-021**: init --write-config 将当前 Embedding 配置（base_url、api_key、model）合并写入 `~/.open-mem/config.yaml`；带 `--no-api-key` 时跳过 api_key 字段
- **OPENMEM-022**: init --write-config 读取现有 config.yaml，仅更新 `embedding` 部分，保留其他已有配置
- **OPENMEM-023**: init 不传 --write-config 时不写入任何配置文件

---

## 8. 测试映射

| 编号 | 测试函数 |
|------|---------|
| OPENMEM-001 | `TestCrud.test_add`, `TestCliAdd.*` |
| OPENMEM-002 | `TestCrud.test_search`, `TestCliSearch.*` |
| OPENMEM-003 | `TestCrud.test_delete`, `TestCrud.test_delete_not_found` |
| OPENMEM-004 | `TestCrud.test_update`, `TestCliUpdate.*` |
| OPENMEM-005 | `TestCrud.test_list`, `TestCliList.*` |
| OPENMEM-006 | `TestCrud.test_stats`, `TestCliStats.*` |
| OPENMEM-007 | `TestCompression`（merge, provenance, log, depth） |
| OPENMEM-008 | `test_compress_protected_memories_are_kept`, `test_compress_skipped_when_not_enough` |
| OPENMEM-009 | `test_merge_strategy_keeps_longer_content`, `test_default_threshold_dedupes_identical` |
| OPENMEM-010 | `test_skip_strategy_rejects_duplicate` |
| OPENMEM-011 | `TestTimeDecay.*` |
| OPENMEM-012 | `TestCliInspect.*` |
| OPENMEM-013 | `TestPersistence.test_reindex_from_sqlite`, `TestPersistence.test_reindex_empty_database` |
| OPENMEM-014 | `TestPersistence.test_reindex_remaps_faiss_ids` |
| OPENMEM-015 | `TestPersistence.test_save_and_load_index`, `test_reload_index`, `test_sqlite_readable` |
| OPENMEM-016 | `TestConcurrency.*` |
| OPENMEM-017 | `TestCliReindex.*`, `TestCliCompress.*`, `TestCliInspect.*` |
| OPENMEM-018 | CLI 测试中带 `--json` 参数者 |
| OPENMEM-019 | `TestCliHelp.test_help` |
| OPENMEM-020 | `TestCliInit.test_init` |
| OPENMEM-021 | `TestCliInit.test_init_write_config_creates_file` |
| OPENMEM-022 | `TestCliInit.test_init_write_config_merges_existing` |
| OPENMEM-023 | `TestCliInit.test_init_without_write_config` |

---

## 9. 测试要求

### 9.1 单元测试覆盖

| 测试模块 | 测试内容 | 覆盖率要求 |
|---------|---------|-----------|
| `test_crud.py` | add, search, delete, update 的基本功能 | 100% |
| `test_compression.py` | 自动压缩逻辑，包括分层过滤、质心选择、provenance 记录 | 90% |
| `test_deduplication.py` | 去重合并，包括 merge 和 skip 两种策略 | 90% |
| `test_decay.py` | 时间衰减的数学正确性 | 100% |
| `test_persistence.py` | FAISS 索引和 SQLite 的持久化与恢复 | 100% |
| `test_cli.py` | 所有 CLI 命令的参数解析与输出格式 | 95% |

### 9.2 集成测试场景

1. **完整生命周期**: 添加 → 搜索 → 更新 → 删除，验证每一步的一致性
2. **大规模数据**: 添加 10000 条记忆后，搜索性能不下降超过 10%
3. **多进程安全**: 同时运行两个 open-mem 进程，不出现数据损坏
4. **跨平台**: 在 macOS、Linux、Windows (WSL2) 上通过全部测试

---

## 10. 交付物清单

| 文件 | 项目路径 | 说明 |
|------|---------|------|
| `memory_engine.py` | `src/dierdanao/open_mem/memory_engine.py` | 核心引擎类，封装 FAISS 和 SQLite 的所有操作 |
| `cli.py` | `src/dierdanao/open_mem/cli.py` | 命令行接口，基于 typer 实现 |
| `config.py` | `src/dierdanao/open_mem/config.py` | 配置管理，读取环境变量和 config.yaml |
| `embedding.py` | `src/dierdanao/open_mem/embedding.py` | Embedding 请求封装 |
| `SKILL.md` | `src/dierdanao/skills/open-mem/SKILL.md` | AI Agent Skill 文件模板 |
| `tests/` | `tests/test_open_mem/` | 完整的单元测试和集成测试 |
| `README.md` | `README.md` | 安装指南、快速开始、CLI 参考 |

---

## 11. 验收标准

以下条件全部满足，视为开发完成：

- 所有 CLI 命令可按 SPEC 定义的格式正常执行
- FAISS 索引文件可被标准 `faiss.read_index()` 直接读取
- SQLite 数据库可通过任何 SQLite 客户端查看
- 单元测试覆盖率 ≥ 90%
- OpenCode / Claude Code Skill 文件可被正确加载并成功调用所有命令
- 不依赖任何 AI Agent 专有 API，可通过纯 Shell 调用
