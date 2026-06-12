---
name: hypothesis-generator
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# hypothesis-generator

## 1. 项目概述

### 1.1 使命定义

一个无 LLM 依赖的命令行工具，基于 open-mem 记忆库中的已有知识，通过规则和模式识别生成可验证的假设命题，为 AI Agent 提供"可能成立的新观点"清单及推导依据。

### 1.2 核心定位

假设挖掘器。利用可配置的推理规则（类比迁移、因果倒置、趋势外推、知识空白反推等），生成结构化的假设命题。所有后续的假设评估和验证规划由 AI Agent 完成。

---

## 2. CLI 接口定义

```bash
hypothesis-generator [OPTIONS]
```

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--topic` | str | 目标主题关键词 | 自动扫描全库 |
| `--rules` | str | 启用规则列表（逗号分隔） | 全部 |
| `--max-hypotheses` | int | 最大生成假设数 | 10 |
| `--search-k` | int | 搜索返回记忆数 | 15 |
| `--novelty-threshold` | float | 新颖度阈值 | 0.7 |
| `--output` | str | json / markdown | json |
| `--open-mem-path` | str | open-mem 路径 | open-mem |

---

## 3. 需求清单

### 3.1 推理规则

- **HYPO-001**: 类比迁移规则 — 两条不同领域记忆生成迁移假设
- **HYPO-002**: 对立补全规则 — 优点记忆能生成反面假设
- **HYPO-003**: 推理规则过滤 — `--rules` 仅输出指定规则的假设

### 3.2 CLI 与输出

- **HYPO-004**: 新颖度过滤 — `--novelty-threshold` 正确过滤
- **HYPO-005**: 空库处理 — 无记忆时输出提示
- **HYPO-006**: Markdown 输出 — 含表格和验证提示
- **HYPO-007**: open-mem 不可用 — 错误提示并退出码 1

---

## 4. 测试映射

| 编号 | 测试函数 |
|------|---------|
| HYPO-001 | `test_analogy_transfer_generates_hypothesis` |
| HYPO-002 | `test_opposite_completion_positive_to_negative` |
| HYPO-003 | `test_rules_filter` |
| HYPO-004 | `test_novelty_threshold_filters` |
| HYPO-005 | `test_empty_memory_list` |
| HYPO-006 | `test_output_markdown`, `test_markdown_output_contains_hypotheses` |
| HYPO-007 | `test_open_mem_not_found` |
