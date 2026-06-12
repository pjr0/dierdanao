---
name: open-mem-client
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# open-mem-client

核心定位：一个无 LLM 依赖的 Python 客户端库，封装 open-mem CLI 的子进程调用，提供类型安全的返回值、自动重试和异常处理，供卫星工具（contradiction-finder、gap-detector 等）统一使用。

## 1. 项目概述

### 1.1 使命定义

open-mem-client 是 open-mem 的 Python SDK。它不直接操作 FAISS 或 SQLite，而是通过 subprocess 调用 open-mem CLI 来执行记忆操作。对所有瞬态错误（CLI 返回非零退出码或超时）自动使用指数退避重试（最多 3 次），将 CLI 的 JSON 输出解析为类型安全的 dataclass 对象返回。

### 1.2 核心目标

- **类型安全**：返回值是强类型的 dataclass（Memory、SearchResult），而非原始 dict
- **健壮性**：自动重试瞬态错误，将 CLI 异常转化为明确的异常类型
- **解耦**：卫星工具不直接调用 subprocess，统一通过 client 操作 open-mem
- **完全本地**：纯 subprocess 调用，无任何网络请求

### 1.3 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 编程语言 | Python 3.10+ | 与 open-mem 一致 |
| 子进程调用 | subprocess.run | 调用 open-mem CLI |
| 重试机制 | tenacity | 指数退避，3 次尝试 |
| 数据模型 | dataclass | 轻量、可类型检查 |
| LLM 调用 | 无 | 纯本地子进程调用 |

---

## 2. API 接口

### 2.1 OpenMemClient

```python
class OpenMemClient:
    def __init__(self, open_mem_path: str = "open-mem"):
        ...
```

构造函数接收 open-mem 可执行文件路径，默认从系统 PATH 查找。

#### 方法一览

| 方法 | 说明 | 返回类型 |
|------|------|---------|
| `add(content, metadata?, skip_dedup?)` | 添加记忆 | `dict[str, Any]` |
| `search(query, top_k?)` | 语义搜索 | `list[SearchResult]` |
| `list_memories(recent?)` | 列出最近记忆 | `list[Memory]` |
| `list_all()` | 列出全部记忆 | `list[Memory]` |
| `stats()` | 统计信息 | `dict[str, Any]` |
| `delete(memory_id)` | 删除记忆 | `dict[str, Any]` |
| `update(memory_id, content)` | 更新记忆 | `dict[str, Any]` |

#### 重试机制

所有方法通过 `_run()` 内部方法调用 open-mem CLI，`_run()` 被 tenacity 装饰器包裹：

- 重试条件：`OpenMemError` 或 `OpenMemTimeout`
- 最大次数：3 次
- 退避策略：指数退避（指数底数默认 2，乘数 0.5 秒）
- 超时：单次调用 30 秒

#### 错误处理

CLI 调用可能抛出三种异常：

| 异常 | 触发条件 | 是否重试 |
|------|---------|---------|
| `OpenMemNotFound` | open-mem 可执行文件不存在 | 否 |
| `OpenMemTimeout` | 子进程超时（30s） | 是 |
| `OpenMemError` | CLI 返回非零退出码 | 是 |

### 2.2 数据模型

#### Memory

```python
@dataclass
class Memory:
    id: str            # 记忆 ID，格式 mem_<uuid4>
    content: str       # 原始文本内容
    metadata: dict     # JSON 格式元数据
    created_at: str    # 创建时间
    updated_at: str    # 更新时间
    is_compressed: bool # 是否为压缩后的记忆
```

#### SearchResult

```python
@dataclass
class SearchResult:
    id: str            # 记忆 ID
    content: str       # 原始文本内容
    score: float       # 相似度分数
    metadata: dict     # JSON 格式元数据
    created_at: str    # 创建时间
    updated_at: str    # 更新时间
```

两者都提供 `from_dict()` 类方法用于从 CLI JSON 输出构造实例。

---

## 3. 需求清单

- **CLIENT-001**: OpenMemClient 通过 subprocess 调用 open-mem CLI，返回类型安全的 dataclass
- **CLIENT-002**: add — 添加记忆成功返回包含 status/memory_id 的 dict
- **CLIENT-003**: search — 语义搜索返回 `list[SearchResult]`，解析 results/matches 字段
- **CLIENT-004**: list_memories — 列出最近 N 条记忆返回 `list[Memory]`
- **CLIENT-005**: list_all — 拉取全部记忆（recent=99999）
- **CLIENT-006**: delete/update/stats — 基本操作返回 dict
- **CLIENT-007**: 重试 — 瞬态错误（非零退出码、超时）自动重试 3 次，指数退避
- **CLIENT-008**: 错误处理 — CLI 不可用时抛出 OpenMemNotFound，超时抛出 OpenMemTimeout，失败抛出 OpenMemError
- **CLIENT-009**: Memory 和 SearchResult dataclass 正确解析 CLI JSON 输出

---

## 4. 测试映射

| 编号 | 测试函数 |
|------|---------|
| CLIENT-001 | `TestClientAdd.test_add_returns_dict` |
| CLIENT-002 | `TestClientAdd.test_add_returns_dict` |
| CLIENT-003 | `TestClientSearch.test_search_returns_search_results`, `test_search_handles_results_field`, `test_search_handles_matches_field`, `test_search_empty` |
| CLIENT-004 | `TestClientList.test_list_returns_memories` |
| CLIENT-005 | `TestClientList.test_list_all` |
| CLIENT-006 | `TestClientDelete.test_delete_returns_dict`, `TestClientUpdate.test_update_returns_dict`, `TestClientStats.test_stats_returns_dict` |
| CLIENT-007 | `TestClientRetry.test_retry_on_failure_then_succeed`, `TestClientRetry.test_retry_exhausted` |
| CLIENT-008 | `TestClientErrors.test_file_not_found`, `TestClientErrors.test_timeout`, `TestClientErrors.test_nonzero_exit`, `TestClientErrors.test_invalid_json` |
| CLIENT-009 | `TestClientSubprocessArgs.test_search_args` |

---

## 5. 交付物清单

| 文件 | 项目路径 | 说明 |
|------|---------|------|
| `client.py` | `src/dierdanao/open_mem_client/client.py` | OpenMemClient 实现（subprocess + retry） |
| `models.py` | `src/dierdanao/open_mem_client/models.py` | Memory 和 SearchResult 数据模型 |
| `exceptions.py` | `src/dierdanao/open_mem_client/exceptions.py` | 异常定义 |
| `tests/` | `tests/test_open_mem_client/` | 单元测试（test_client.py，17 个测试） |

> 注意：open-mem-client 是纯 Python 库，无 CLI 入口，无 SKILL.md。

---

## 6. 验收标准

- 所有方法通过 subprocess 调用 open-mem，正确解析 JSON 输出
- 瞬态错误场景下自动重试（最多 3 次，指数退避）
- CLI 不可用时抛出明确异常，不崩溃
- Memory.from_dict 和 SearchResult.from_dict 正确处理缺失字段
- 所有测试通过
