---
name: open-mem
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# open-mem

## 1. 项目概述

### 1.1 使命定义

一个独立、通用、可迁移的本地向量记忆系统。平台无关，不依赖任何特定 AI 框架，仅通过标准 CLI 接口暴露能力。所有数据 100% 本地存储，基于向量嵌入实现语义级存储与检索。

### 1.2 核心目标

- **本地优先**：所有数据存储在用户设备上，无云端依赖
- **语义记忆**：基于向量嵌入实现语义级存储与检索
- **自动组织**：内置记忆压缩、去重合并、时间衰减等智能管理能力
- **即时迁移**：FAISS 标准格式索引，可被任何支持 FAISS 的工具读取

### 1.3 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 向量索引 | FAISS IndexIDMap + IndexFlatIP | Meta 官方维护，十亿级性能 |
| 元数据存储 | SQLite | 零配置、轻量嵌入、与 FAISS 互补 |
| Embedding | 本地部署（默认 localhost:8080） | 支持任何 OpenAI 兼容接口 |
| 编程语言 | Python 3.10+ | FAISS 绑定最成熟 |
| CLI 框架 | typer | 类型提示、自动文档、AI 友好 |

---

## 2. 核心功能规格

### 2.1 记忆 CRUD

#### add（添加记忆）

- 输入：文本内容 + 可选元数据（dict）
- 输出：唯一记忆 ID（格式 `mem_<uuid4>`）
- 行为：Embedding 生成向量 → 写入 FAISS 索引 → 写入 SQLite → 返回 ID

#### search（语义搜索）

- 输入：查询文本 + top_k（默认 5）
- 输出：记忆列表，含 ID、内容、相似度分数、元数据
- 行为：Embedding 查询 → FAISS 内积搜索 → 从 SQLite 检索完整数据 → 按相似度降序返回

#### delete（删除记忆）

- 输入：记忆 ID
- 输出：success / not_found
- 行为：从 FAISS 移除向量 → 从 SQLite 删除行

#### update（更新记忆）

- 输入：记忆 ID + 新内容
- 行为：移除旧向量 → 对新内容 Embedding → 写入 FAISS → 更新 SQLite

#### reindex（重建 FAISS 索引）

- 输入：无
- 输出：重建记忆数、向量维度
- 行为：从 SQLite 查询全部记忆 → 创建空白 FAISS IndexIDMap → 逐条重新嵌入 → faiss_id 重映射为连续编号 → 覆盖保存
- 触发场景：Embedding 服务崩溃导致 FAISS/SQLite 不一致、FAISS 索引损坏

### 2.2 智能记忆管理

#### compress（自动压缩）

- 触发：`open-mem compress --topic <主题>`
- 行为：
  1. 搜索主题下语义最相关的记忆（top-K）
  2. 分层过滤：protected 记忆保留 → 已压缩跳过 → raw 进入压缩
  3. 选取质心最近邻的代表记忆
  4. 记录 provenance（压缩来源、深度、主题、数量）到 metadata
  5. 可选删除原始记忆（`--keep-originals` 控制）
- 阈值：`OPENMEM_COMPRESSION_THRESHOLD`（默认 50）

#### deduplicate（去重合并）

- 触发：add 时自动执行（`--no-dedup` 跳过）
- 行为：搜索 top-3 相似记忆 → 最高相似度超过阈值（默认 0.92）时：
  - merge 模式：保留更长内容
  - skip 模式：拒绝添加，返回已有 ID
- 策略：`OPENMEM_DEDUP_STRATEGY`（merge | skip）

#### decay（时间衰减）

- 公式：`final_score = similarity × (1 + α × e^(-β × age_in_days))`
- 启用：`OPENMEM_ENABLE_TIME_DECAY=true`
- α、β 分别通过 `OPENMEM_DECAY_ALPHA` 和 `OPENMEM_DECAY_BETA` 配置

### 2.3 数据持久化

#### 目录结构

```
<project>/         或  ~/.open-mem/
└── .open-mem/           └── data/
    ├── faiss.index          ├── faiss.index
    ├── metadata.db          ├── metadata.db
    └── logs/                └── logs/
```

#### SQLite 表结构

```sql
-- 记忆表
CREATE TABLE memories (
    id TEXT PRIMARY KEY,              -- mem_<uuid4>
    content TEXT NOT NULL,            -- 原始文本
    metadata TEXT DEFAULT '{}',       -- JSON 元数据
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    faiss_id INTEGER NOT NULL,        -- FAISS 索引位置
    is_compressed BOOLEAN DEFAULT 0
);

-- 压缩日志表
CREATE TABLE compression_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT,
    source_ids TEXT,                   -- JSON 数组
    result_id TEXT,
    depth INTEGER DEFAULT 1,           -- 压缩层级
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### FAISS 索引

- 类型：IndexIDMap(IndexFlatIP(dim))
- 距离度量：内积（Inner Product）
- 维度：由 Embedding 模型决定（默认 1024）

---

## 3. CLI 接口定义

### 3.1 命令总览

| 命令 | 用途 | 示例 |
|------|------|------|
| `add` | 添加记忆 | `open-mem add "内容" --meta '{}'` |
| `search` | 语义搜索 | `open-mem search "查询" --top-k 5` |
| `delete` | 删除记忆 | `open-mem delete --id mem_xxx` |
| `update` | 更新记忆 | `open-mem update --id mem_xxx --content "新内容"` |
| `compress` | 压缩记忆 | `open-mem compress --topic "主题"` |
| `list` | 列出记忆 | `open-mem list --recent 10` |
| `stats` | 统计信息 | `open-mem stats` |
| `inspect` | 查看压缩溯源 | `open-mem inspect --id mem_xxx` |
| `reindex` | 重建 FAISS 索引 | `open-mem reindex` |
| `init` | 初始化引擎 | `open-mem init` |

### 3.2 通用参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--data-dir` | 数据存储目录 | 自动检测 |
| `--config` | 配置文件路径 | `~/.open-mem/config.yaml` |
| `--json` | JSON 格式输出 | false |
| `--verbose` | 详细日志 | false |

### 3.3 输出格式

人类可读模式（默认）：
```
✓ 记忆已添加 (ID: mem_abc123)
  内容: 微服务架构采用独立数据库模式
```

JSON 模式：
```json
{"status": "success", "memory_id": "mem_abc123", "content": "..."}
```

---

## 4. 环境变量与配置

### 4.1 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPENMEM_DATA_DIR` | 数据存储目录 | 自动检测 |
| `OPENMEM_EMBEDDING_MODEL` | Embedding 模型 | default |
| `OPENMEM_EMBEDDING_API_KEY` | API 密钥 | sk-noop |
| `OPENMEM_EMBEDDING_BASE_URL` | API 地址 | http://localhost:8080/v1 |
| `OPENMEM_COMPRESSION_THRESHOLD` | 压缩阈值 | 50 |
| `OPENMEM_DEDUP_THRESHOLD` | 去重阈值 | 0.92 |
| `OPENMEM_DEDUP_STRATEGY` | 去重策略 | merge |
| `OPENMEM_ENABLE_TIME_DECAY` | 启用时间衰减 | false |
| `OPENMEM_DECAY_ALPHA` | 衰减 α | 0.3 |
| `OPENMEM_DECAY_BETA` | 衰减 β | 0.02 |

### 4.2 配置文件（config.yaml）

```yaml
data_dir: ".open-mem"
embedding:
  base_url: "http://localhost:8080/v1"
memory:
  compression_threshold: 50
  dedup_threshold: 0.92
  dedup_strategy: skip
time_decay:
  enabled: false
  alpha: 0.3
  beta: 0.02
```

---

## 5. AI Agent 分析指引

1. **记忆存储**：当用户表达需要被记住的内容时，调用 `open-mem add` 存储
2. **记忆检索**：当用户询问之前讨论过的内容时，调用 `open-mem search` 语义搜索
3. **知识维护**：定期调用 `open-mem compress` 压缩冗余记忆，`open-mem stats` 查看统计
4. **故障修复**：Embedding 服务崩溃后调用 `open-mem reindex` 重建 FAISS 索引

---

## 6. 需求清单

- **OPENMEM-001**: add 添加记忆成功，返回唯一 memory_id
- **OPENMEM-002**: search 语义搜索返回相似记忆并按分数排序
- **OPENMEM-003**: delete 删除现有记忆返回 success，不存在返回 not_found
- **OPENMEM-004**: update 更新记忆内容
- **OPENMEM-005**: list 列出最近记忆
- **OPENMEM-006**: stats 返回统计信息
- **OPENMEM-007**: compress 压缩主题下多条记忆，记录 provenance
- **OPENMEM-008**: compress 跳过 protected 和已压缩的记忆
- **OPENMEM-009**: deduplicate merge/skip 策略、默认阈值行为
- **OPENMEM-010**: 去重 skip 策略拒绝重复添加
- **OPENMEM-011**: decay 时间衰减数学正确性
- **OPENMEM-012**: inspect 查看记忆详细信息及压缩溯源
- **OPENMEM-013**: reindex 从 SQLite 重建 FAISS 索引
- **OPENMEM-014**: reindex 后 faiss_id 连续编号
- **OPENMEM-015**: save/load 索引持久化后可恢复
- **OPENMEM-016**: 并发写入互斥锁安全
- **OPENMEM-017**: CLI compress/inspect/reindex 参数正确解析
- **OPENMEM-018**: JSON 模式输出合法 JSON
- **OPENMEM-019**: help 列出所有子命令
- **OPENMEM-020**: init 初始化引擎返回维度信息

---

## 7. 测试映射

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

---

## 8. 验收标准

- 所有 CLI 命令可按 SPEC 定义正常执行
- FAISS 索引文件可被标准 `faiss.read_index()` 直接读取
- SQLite 数据库可通过任何 SQLite 客户端查看
- 单元测试覆盖全部 CRUD（add/search/delete/update）路径
- 压缩记录 provenance 和 depth，protected 记忆不被压缩
- 去重 merge/skip 两种策略均正确
- reindex 从 SQLite 重建后搜索正常，faiss_id 连续
- 并发写入互斥锁生效，无数据损坏
