---
name: open-mem
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# open-mem

## 1. 项目概述

### 1.1 使命定义

平台无关的本地记忆引擎。不依赖任何特定 AI 框架，仅通过标准 CLI 接口暴露能力。所有数据 100% 本地存储，基于向量嵌入实现语义级存储与检索。

### 1.2 核心能力

- **语义记忆**：FAISS + SQLite，语义级存储与检索
- **自动组织**：内置记忆压缩、去重合并、时间衰减
- **CRUD**：add / search / delete / update / list
- **修复**：reindex 从 SQLite 重建 FAISS 索引
- **检查**：inspect 查看压缩溯源

---

## 2. CLI 接口定义

```bash
open-mem <command> [OPTIONS]
```

| 命令 | 说明 |
|------|------|
| `add` | 添加记忆 |
| `search` | 语义搜索 |
| `delete` | 删除记忆 |
| `update` | 更新记忆 |
| `list` | 列出记忆 |
| `stats` | 统计信息 |
| `compress` | 压缩记忆 |
| `inspect` | 查看压缩溯源 |
| `reindex` | 重建 FAISS 索引 |
| `init` | 初始化引擎 |

---

## 3. 需求清单

### 3.1 CRUD 操作

- **OPENMEM-001**: add 添加记忆成功，返回唯一 memory_id
- **OPENMEM-002**: search 语义搜索返回相似记忆并按分数排序
- **OPENMEM-003**: delete 删除现有记忆返回 success，不存在返回 not_found
- **OPENMEM-004**: update 更新记忆内容
- **OPENMEM-005**: list 列出最近记忆
- **OPENMEM-006**: stats 返回统计信息

### 3.2 智能管理

- **OPENMEM-007**: compress 压缩主题下多条记忆，记录 provenance
- **OPENMEM-008**: compress 跳过 protected 和已压缩的记忆
- **OPENMEM-009**: deduplicate merge 策略保留更长内容
- **OPENMEM-010**: deduplicate skip 策略拒绝重复添加
- **OPENMEM-011**: decay 时间衰减数学正确性
- **OPENMEM-012**: inspect 查看记忆详细信息及压缩溯源

### 3.3 持久化与修复

- **OPENMEM-013**: reindex 从 SQLite 重建 FAISS 索引
- **OPENMEM-014**: reindex 后 faiss_id 连续编号
- **OPENMEM-015**: save/load 索引持久化后可恢复
- **OPENMEM-016**: 并发写入互斥锁安全

### 3.4 CLI 参数

- **OPENMEM-017**: 所有 CLI 命令参数正确解析
- **OPENMEM-018**: `--json` 输出合法 JSON
- **OPENMEM-019**: `--help` 列出所有子命令
- **OPENMEM-020**: init 初始化引擎返回维度信息

---

## 4. 测试映射

| 编号 | 测试函数 |
|------|---------|
| OPENMEM-001 | `TestCrud.test_add`, `TestCliAdd.*` |
| OPENMEM-002 | `TestCrud.test_search`, `TestCliSearch.*` |
| OPENMEM-003 | `TestCrud.test_delete`, `TestCrud.test_delete_not_found` |
| OPENMEM-004 | `TestCrud.test_update`, `TestCliUpdate.*` |
| OPENMEM-005 | `TestCrud.test_list`, `TestCliList.*` |
| OPENMEM-006 | `TestCrud.test_stats`, `TestCliStats.*` |
| OPENMEM-007 | `TestCompression.*` (compress_merges_multiple, _records_provenance, _writes_to_compression_log, _depth_increments) |
| OPENMEM-008 | `test_compress_protected_memories_are_kept`, `test_compress_skipped_when_not_enough_memories` |
| OPENMEM-009 | `test_merge_strategy_keeps_longer_content` |
| OPENMEM-010 | `test_skip_strategy_rejects_duplicate` |
| OPENMEM-011 | `TestTimeDecay.*` (all 5 tests) |
| OPENMEM-012 | `TestCliInspect.*` (inspect_not_found, inspect_existing) |
| OPENMEM-013 | `TestPersistence.test_reindex_from_sqlite`, `TestPersistence.test_reindex_empty_database` |
| OPENMEM-014 | `TestPersistence.test_reindex_remaps_faiss_ids` |
| OPENMEM-015 | `TestPersistence.test_save_and_load_index` |
| OPENMEM-016 | `TestConcurrency.*` (lock_prevents_concurrent_access, lock_released_after_close) |
| OPENMEM-017 | `TestCliReindex.*`, `TestCliCompress.*`, `TestCliInspect.*` |
| OPENMEM-018 | All CLI tests using `--json` flag |
| OPENMEM-019 | `TestCliHelp.test_help` |
| OPENMEM-020 | `TestCliInit.test_init` |
