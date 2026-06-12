---
name: contradiction-finder
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# contradiction-finder

## 1. 项目概述

### 1.1 使命定义

一个无 LLM 依赖的命令行工具，扫描 open-mem 记忆库，通过语义相似度和对立规则识别可能存在的逻辑矛盾，为 AI Agent 提供矛盾对清单及证据。

### 1.2 核心定位

矛盾检测扫描器。不调用任何外部 AI，只通过 open-mem list 获取全部记忆，在本地计算记忆间的语义相似度，结合可配置的对立词库、否定模式、元数据对立标记，筛选出"高度相似但内容可能冲突"的记忆对。

---

## 2. CLI 接口定义

```bash
contradiction-finder [OPTIONS]
```

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--similarity-threshold` | float | 语义相似度下限 | 0.75 |
| `--output` | str | json / markdown | json |
| `--open-mem-path` | str | open-mem 可执行文件路径 | open-mem |
| `--dictionary` | Path | 自定义对立词库文件路径 | 内建默认 |
| `--max-pairs` | int | 最大返回矛盾对数量 | 20 |

---

## 3. 需求清单

- **CONTR-001**: 对立关键词检测 — 预置一对含对立词的记忆，能检测出矛盾
- **CONTR-002**: 否定模式检测 — 一条肯定记忆和一条否定记忆，能检测出否定模式
- **CONTR-003**: 相似度过滤 — 设置高阈值时只返回超过阈值的矛盾对
- **CONTR-004**: 自定义词库 — 指定外部词典文件，覆盖内建对立词
- **CONTR-005**: 空库处理 — 记忆为空时输出提示，不崩溃
- **CONTR-006**: 无矛盾时 — 返回空矛盾列表
- **CONTR-007**: Markdown 输出 — 生成包含表格和提示的报告
- **CONTR-008**: open-mem 不可用 — 错误提示并退出码 1

---

## 4. 测试映射

| 编号 | 测试函数 |
|------|---------|
| CONTR-001 | `test_detect_opposition_keywords`, `test_scan_with_opposition` |
| CONTR-002 | `test_detect_negation_a_negates`, `test_detect_negation_b_negates` |
| CONTR-003 | `test_scan_similarity_threshold_filters`, `test_cli_similarity_threshold_high` |
| CONTR-004 | `test_load_custom_dictionary`, `test_custom_dictionary_affects_scan`, `test_cli_dictionary_not_found` |
| CONTR-005 | `test_scan_empty`, `test_output_json_empty`, `test_output_markdown_empty` |
| CONTR-006 | `test_scan_no_contradiction` |
| CONTR-007 | `test_output_markdown_with_contradictions`, `test_markdown_output_contains_table` |
| CONTR-008 | `test_cli_open_mem_not_found`, `test_fetch_memories_not_found` |
