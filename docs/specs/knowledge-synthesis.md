---
name: knowledge-synthesis
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# knowledge-synthesis

## 1. 项目概述

### 1.1 使命定义

一个无 LLM 依赖的命令行工具，识别 open-mem 记忆库中达到"合成阈值"的主题簇，将候选记忆打包输出，由 AI Agent 自主完成知识的归纳、提炼与升华。

### 1.2 核心定位

知识合成触发器。只通过 open-mem search / list 发现某个主题下积累了足够多的相关记忆，然后将这些记忆聚合输出为"合成候选包"。

---

## 2. CLI 接口定义

```bash
knowledge-synthesis [OPTIONS]
```

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--topic` | str | 合成目标主题关键词 | 自动选择最大簇 |
| `--min-count` | int | 触发合成的最低记忆数 | 5 |
| `--search-k` | int | 搜索返回的最大记忆数 | 30 |
| `--output` | str | json / markdown | json |
| `--open-mem-path` | str | open-mem 路径 | open-mem |

---

## 3. 需求清单

### 3.1 合成逻辑

- **SYNTH-001**: 指定主题合成 — 足够记忆时返回 `status: "ready"` 和候选列表
- **SYNTH-002**: 数量不足 — 记忆数低于阈值时返回 `status: "insufficient"`
- **SYNTH-003**: 自动模式 — 不指定 `--topic` 时自动选择最大主题簇
- **SYNTH-004**: 去重检测 — 高度重复的记忆对出现在 `duplicates` 中

### 3.2 错误处理与输出

- **SYNTH-005**: 空库处理 — 无记忆时输出清晰提示
- **SYNTH-006**: Markdown 输出 — 含表格和合成建议
- **SYNTH-007**: open-mem 不可用 — 错误提示并退出码 1

---

## 4. 测试映射

| 编号 | 测试函数 |
|------|---------|
| SYNTH-001 | `test_end_to_end_with_topic` |
| SYNTH-002 | `test_end_to_end_insufficient`, `test_synthesize_with_topic_insufficient`, `test_synthesize_without_topic_insufficient` |
| SYNTH-003 | `test_auto_select_topic_selects_largest_cluster`, `test_auto_select_topic_insufficient` |
| SYNTH-004 | `test_end_to_end_with_duplicates`, `test_duplicate_in_result`, `test_detect_duplicates_identical` |
| SYNTH-005 | `test_empty_library`, `test_compute_similarities_empty`, `test_detect_duplicates_empty` |
| SYNTH-006 | `test_markdown_output_from_cli`, `test_output_markdown_ready`, `test_output_markdown_insufficient`, `test_output_markdown_with_duplicates` |
| SYNTH-007 | `test_cli_open_mem_not_found`, `test_fetch_memories_not_found`, `test_synthesize_with_topic_error` |
