---
name: knowledge-linker
version: 2.0.0
status: stable
last_updated: 2026-06-13
---

# knowledge-linker

## 1. 项目概述

### 1.1 使命定义

通用知识关联查询工具。一个无 LLM 依赖的命令行工具，专注于从 open-mem 本地记忆库中检索与给定文本语义相近的记忆。不分析关系，不生成洞察，只返回最相关的记忆条目。所有后续的知识关联分析、关系判断、链接建议由 AI Agent 完成。

### 1.2 核心目标

- **极简**：零外部 AI 调用，只做查询
- **解耦**：与具体分析逻辑完全分离，可被任何工具或脚本使用
- **精准传递上下文**：为 AI Agent 提供足够的相关记忆和元数据
- **完全本地**：只依赖本地的 open-mem，数据不出设备

### 1.3 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 编程语言 | Python 3.10+ | 与 open-mem 一致 |
| CLI 框架 | typer | 轻量、自动文档、AI 友好 |
| 子进程调用 | subprocess.run | 调用 open-mem search CLI |
| LLM 调用 | 无 | 完全由 AI Agent 推理替代 |

### 1.4 去分析化设计

- 不包含 LLM 调用：无 API 密钥、模型、prompt 相关配置
- 不输出关系标签或理由：输出结果中仅有 memory_id、content、similarity、metadata 字段
- 链接建议交由 AI Agent，根据返回的记忆自行推理关系

---

## 2. 核心功能规格

### 2.1 工作流程

1. 接收用户输入的新知识文本
2. 调用 open-mem search "<新知识文本>" --top-k <N> --json 获取语义相近的已有记忆
3. 根据 `--threshold` 过滤低分记忆
4. 按指定格式（JSON / Markdown）输出候选记忆列表
5. 不进行任何关系分析、分类或建议链接生成

---

## 3. CLI 接口定义

### 3.1 命令

```bash
knowledge-linker <content> [OPTIONS]
```

### 3.2 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `content` | str (位置) | 待查询的新知识文本，必填 | - |
| `--top-k` | int | 从 open-mem 检索的记忆数量 | 5 |
| `--threshold` | float | 相似度阈值，只返回分数 >= 此值的记忆 | 0.65 |
| `--output` | str | 输出格式：json 或 markdown | json |
| `--open-mem-path` | str | open-mem 可执行文件路径 | open-mem |
| `--include-metadata` | flag | 在输出中包含元数据字段 | False |

已移除参数（因无 LLM 调用）：--model, --api-key, --base-url, --dry-run

### 3.3 输出格式

#### JSON 输出

```json
{
  "source": "我们正在从单体架构迁移到微服务",
  "query_time": "2026-05-15T12:00:00Z",
  "threshold": 0.65,
  "matches": [
    {
      "memory_id": "mem_abc123",
      "content": "微服务架构中，每个服务有自己独立的数据库",
      "similarity": 0.87,
      "metadata": {"source": "obsidian/微服务.md", "title": "微服务数据库设计"}
    }
  ]
}
```

#### Markdown 输出

```markdown
## 🔍 相关记忆查询

**查询内容**: 我们正在从单体架构迁移到微服务

| 相似度 | 记忆 ID | 内容摘要 |
|:---|:---|:---|
| 0.87 | mem_abc123 | 微服务架构中，每个服务有自己独立的数据库 |
```

---

## 4. 配置与环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPEN_MEM_PATH` | open-mem 可执行文件路径 | open-mem |

---

## 5. AI Agent 分析指引

1. **接收查询结果**：解析返回的 JSON，提取 `matches` 数组
2. **评估相似度**：优先关注 similarity >= 0.75 的记忆，0.65-0.75 作为弱相关参考
3. **自行判断关系**：阅读每条匹配记忆的内容，推断关系类别（相似/补充/矛盾/因果/实践应用）
4. **生成建议链接**：若匹配记忆的元数据包含 title，使用 `[[title]]` 格式
5. **不调用任何外部 API**

---

## 6. 需求清单

- **LINK-001**: 正常查询 — 输入文本，返回包含 matches 数组的合法 JSON
- **LINK-002**: 阈值过滤 — `--threshold` 只返回高于阈值的记忆
- **LINK-003**: Markdown 输出 — 包含表格和提示语，不含分析结论
- **LINK-004**: open-mem 不可用 — 错误提示并退出码 1
- **LINK-005**: 空结果 — 无匹配或全部低于阈值时不崩溃

---

## 7. 测试映射

| 编号 | 测试函数 |
|------|---------|
| LINK-001 | `test_normal_query_json` |
| LINK-002 | `test_threshold_filter`, `test_high_threshold_no_results` |
| LINK-003 | `test_output_markdown`, `test_output_markdown_no_analysis` |
| LINK-004 | `test_search_error`, `test_open_mem_search_error` |
| LINK-005 | `test_empty_results` |

---

## 8. 验收标准

- knowledge-linker "测试文本" --output json 返回合法 JSON，包含 matches 数组
- 每条 match 包含 memory_id、content、similarity，无 relation 或 reason 字段
- `--threshold` 参数正确过滤低分记忆
- `--output markdown` 生成可读表格，不包含分析结论
- 无任何网络请求（除调用本地 open-mem 子进程外）
- open-mem 不可用时输出人类可读的错误信息
