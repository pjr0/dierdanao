---
name: knowledge-linker
version: 2.0.0
status: stable
last_updated: 2026-06-13
---

# knowledge-linker

## 1. 项目概述

### 1.1 使命定义

一个无 LLM 依赖的命令行工具，专注于从 open-mem 本地记忆库中检索与给定文本语义相近的记忆。不分析关系，不生成洞察，只返回最相关的记忆条目。

### 1.2 核心定位

轻量的语义记忆查询器。零外部 AI 调用，只做查询。为 AI Agent 提供候选关联记忆，由 AI Agent 自主完成关联分析与洞察生成。

---

## 2. CLI 接口定义

```bash
knowledge-linker <content> [OPTIONS]
```

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `content` | str (位置) | 待查询的文本，必填 | - |
| `--top-k` | int | 检索记忆数量 | 5 |
| `--threshold` | float | 相似度阈值 | 0.65 |
| `--output` | str | json / markdown | json |
| `--open-mem-path` | str | open-mem 路径 | open-mem |
| `--include-metadata` | flag | 输出中包含元数据字段 | False |

---

## 3. 需求清单

- **LINK-001**: 正常查询 — 输入文本，返回包含 matches 数组的合法 JSON
- **LINK-002**: 阈值过滤 — `--threshold` 只返回高于阈值的记忆
- **LINK-003**: Markdown 输出 — 包含表格和提示语，不含分析结论
- **LINK-004**: open-mem 不可用 — 错误提示并退出码 1
- **LINK-005**: 空结果 — 无匹配或全部低于阈值时不崩溃

---

## 4. 测试映射

| 编号 | 测试函数 |
|------|---------|
| LINK-001 | `test_normal_query_json` |
| LINK-002 | `test_threshold_filter`, `test_high_threshold_no_results` |
| LINK-003 | `test_output_markdown`, `test_output_markdown_no_analysis` |
| LINK-004 | `test_search_error`, `test_open_mem_search_error` |
| LINK-005 | `test_empty_results` |
