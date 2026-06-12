---
name: gap-detector
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# gap-detector

## 1. 项目概述

### 1.1 使命定义

一个无 LLM 依赖的命令行工具，扫描本地 open-mem 记忆库，通过密度分析和聚类识别知识覆盖的薄弱区域，为 AI Agent 提供"应该补什么"的候选清单。

### 1.2 核心定位

知识空白扫描器。通过 open-mem list 拉取全部记忆，对内容进行本地文本聚类和密度分析，找出"记忆数量明显偏少"或"主题之间缺少连接"的区域。

---

## 2. CLI 接口定义

```bash
gap-detector [OPTIONS]
```

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--clusters` | int | 聚类簇数，0 为自动选择 | 0 |
| `--min-cluster-size` | int | 最少记忆数阈值 | 3 |
| `--min-density` | float | 最低内聚度阈值 | 0.35 |
| `--island-threshold` | float | 孤岛判断的相似度上限 | 0.3 |
| `--output` | str | json / markdown | json |
| `--open-mem-path` | str | open-mem 路径 | open-mem |
| `--top-keywords` | int | 每簇关键词数量 | 5 |

---

## 3. 需求清单

- **GAP-001**: 正常扫描 — 预置 30+ 条记忆，正确返回空白报告
- **GAP-002**: 空库处理 — 无记忆时返回明确提示而非崩溃
- **GAP-003**: 单记忆库 — 只有 1 条记忆时，全部标记为孤岛
- **GAP-004**: 均匀分布 — 所有簇大小相近时，无严重空白
- **GAP-005**: Markdown 输出 — 含表格和提示语
- **GAP-006**: open-mem 不可用 — 错误提示并退出码 1
- **GAP-007**: 自动 K 值 — `--clusters 0` 时自动选择合理簇数
- **GAP-008**: 密度计算 — 内聚度数值在 0-1 范围内，空簇可正确处理

---

## 4. 测试映射

| 编号 | 测试函数 |
|------|---------|
| GAP-001 | `test_30_plus_memories_identifies_sparsity` |
| GAP-002 | `test_empty_memory_list`, `test_empty_memories_no_crash` |
| GAP-003 | `test_single_memory_all_islands` |
| GAP-004 | `test_no_gaps_for_balanced_clusters` |
| GAP-005 | `test_output_markdown` |
| GAP-006 | `test_cli_open_mem_not_found` |
| GAP-007 | `test_cluster_auto_k`, `test_auto_select_k`, `test_auto_select_k_returns_1_for_single_sample` |
| GAP-008 | `test_compute_density`, `test_compute_density_empty_cluster` |
