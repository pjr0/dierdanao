---
name: knowledge-synthesis
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# knowledge-synthesis

核心定位：一个无 LLM 依赖的命令行工具，识别 open-mem 记忆库中达到"合成阈值"的主题簇，将候选记忆打包输出，由 AI Agent 自主完成知识的归纳、提炼与升华。

## 1. 项目概述

### 1.1 使命定义

knowledge-synthesis 是一个知识合成触发器。它不调用任何外部 AI，只通过 open-mem search 和 open-mem list 发现某个主题下积累了足够多的相关记忆，然后将这些记忆聚合输出为一个"合成候选包"。所有后续的归纳总结、高阶提炼、洞察生成，完全由 AI Agent 用其内建推理能力完成。

### 1.2 核心目标

- **识别合成时机**：当某主题记忆数达到阈值时，自动触发合成提醒
- **精准聚合**：通过语义搜索，聚拢同一主题下的全部相关记忆
- **提供合成素材**：为 AI Agent 提供完整的候选记忆列表及统计信息
- **完全本地**：只依赖 open-mem，零外部调用

### 1.3 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 编程语言 | Python 3.10+ | 与 open-mem 一致 |
| CLI 框架 | typer | 轻量、AI 友好 |
| 数据源 | subprocess.run | 调用 open-mem search / open-mem list 获取相关记忆 |
| 聚类与去重 | TF-IDF + 余弦相似度 | 纯本地计算，识别重复/高度重叠的记忆 |
| LLM 调用 | 无 | 完全由 AI Agent 内建推理替代 |

---

## 2. 核心功能规格

### 2.1 工作流程

1. 接收用户输入的主题关键词，或通过 `open-mem list --json` 获取全量记忆并自动识别当前最"成熟"的主题簇
2. 若指定了主题关键词：调用 `open-mem search "<主题>" --top-k <N> --json` 获取相关记忆
3. 若未指定主题（自动模式）：拉取全量记忆，用 TF-IDF + 聚类识别记忆数最多的主题簇
4. 判断聚合后的记忆数量是否 >= `--min-count`（默认 5 条），低于此值则提示"该主题尚不满足合成条件"
5. 对候选记忆进行去重：计算记忆间的成对相似度，标记高度重复（>0.92）的记忆，建议 AI Agent 合并这些高度相似项
6. 按时间顺序（最新优先）排列候选记忆，输出合成候选包
7. 不进行任何归纳总结或新内容生成

### 2.2 输出内容

合成候选包包含：
- 主题标签
- 候选记忆列表（按时间排序，每条含 ID、内容、元数据）
- 记忆数量、时间跨度
- 高度重复的记忆对（建议先合并）
- 合成指引（供 AI Agent 参考的提示语）

---

## 3. CLI 接口定义

### 3.1 命令

```bash
knowledge-synthesis [OPTIONS]
```

### 3.2 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--topic` | str | 合成目标主题关键词 | 自动选择最大簇 |
| `--min-count` | int | 触发合成的最低记忆数阈值 | 5 |
| `--search-k` | int | 搜索时返回的最大记忆数 | 30 |
| `--output` | str | 输出格式：json 或 markdown | json |
| `--open-mem-path` | str | open-mem 可执行文件路径 | open-mem |
| `--json` | flag | 强制 JSON 输出 | False |

### 3.3 输出格式

#### JSON 输出 — 合成就绪 (status: "ready")

```json
{
  "topic": "微服务数据库",
  "scan_time": "2026-05-15T18:00:00Z",
  "total_candidates": 8,
  "time_span": {
    "earliest": "2026-05-10T09:00:00Z",
    "latest": "2026-05-15T12:00:00Z"
  },
  "status": "ready",
  "candidates": [
    {
      "memory_id": "mem_001",
      "content": "微服务架构中，每个服务有自己独立的数据库",
      "metadata": {"title": "微服务数据库设计"}
    }
  ],
  "duplicates": [
    {
      "memory_a": "mem_001",
      "memory_b": "mem_005",
      "similarity": 0.94,
      "suggestion": "这两条记忆高度重复，建议先合并再参与合成"
    }
  ]
}
```

#### JSON 输出 — 数量不足 (status: "insufficient")

```json
{
  "topic": "容器安全",
  "total_candidates": 3,
  "status": "insufficient",
  "message": "该主题仅 3 条记忆，不足最低合成阈值 5 条。建议继续积累。"
}
```

#### Markdown 输出

```markdown
## 知识合成候选包

**主题**: 微服务数据库
**候选记忆数**: 8 | **时间跨度**: 2026-05-10 ~ 2026-05-15
**状态**: 满足合成条件

### 候选记忆（按时间排序）

| # | 时间 | 内容摘要 |
|:---|:---|:---|
| 1 | 05-15 | 我们正在从单体架构迁移到微服务，数据库拆分是最大挑战 |
| 2 | 05-14 | 分布式事务的 Saga 模式适合最终一致性场景 |

### 高度重复记忆

| 记忆 A | 记忆 B | 相似度 |
|:---|:---|:---|
| mem_001: 微服务架构中... | mem_005: K8s 是容器编排... | 0.94 |

> **合成建议**：请阅读以上记忆，执行以下步骤：
> 1. 先合并高度重复的记忆对
> 2. 提炼各条记忆的核心观点
> 3. 发现观点间的层次关系（核心原则 → 具体模式 → 实践经验）
> 4. 整合为一条结构化的知识总结，可用 Markdown 格式输出
> 5. 将合成结果保存为新记忆，并通过 `open-mem add` 存入知识库
```

---

## 4. 配置与环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPEN_MEM_PATH` | open-mem 可执行文件路径 | open-mem |

无 LLM 相关配置。

---

## 5. AI Agent 分析指引

### 5.1 Skill 命令映射

- 指定主题合成: `command("knowledge-synthesis --topic '微服务数据库' --output json")`
- 自动选择最成熟主题: `command("knowledge-synthesis --output json")`
- 快速查看: `command("knowledge-synthesis --topic '微服务' --output markdown")`

### 5.2 分析步骤

1. **检查状态**：若返回 `status: "insufficient"`，告知用户该主题记忆不足，建议继续积累。若返回 `status: "ready"`，继续下一步
2. **处理重复记忆**：查看 `duplicates` 数组，对高度重复的记忆对，建议用户删除或合并。可调用 `open-mem update` 将重复记忆合并为一条
3. **逐条阅读候选记忆**：提取每条记忆的核心观点（一句话概括）。识别观点间的层次：哪些是**原则/理论**，哪些是**模式/方法**，哪些是**实践/案例**
4. **生成合成总结**：按"总-分"结构组织——先给出该主题的 1-2 句总体描述，然后按层次展开（原则 → 方法 → 案例）。标注每条观点的来源记忆 ID，保留可追溯性
5. **存入知识库**：将合成结果用 `open-mem add "合成内容" --meta '{"type":"synthesis","topic":"...","sources":["mem_001",...]}'` 存入。可选调用 `open-mem compress --topic "..."` 清理原始散落记忆
6. **不调用任何外部 API**，完全使用你自身的推理能力

### 5.3 示例对话

用户："帮我合成微服务数据库方面的知识"

- 调用 `knowledge-synthesis --topic "微服务数据库"`
- 若 ready，逐条分析记忆，输出：

```
## 微服务数据库 — 知识合成
**核心原则**: 微服务架构倡导每个服务拥有独立数据库，以实现松耦合和独立部署。
**常见模式**: Saga 用于处理分布式事务，CQRS 用于跨服务查询。
**实践经验**: 我们正在从单体迁移，数据库拆分面临事务一致性挑战。
**来源**: mem_001, mem_002, mem_003
已将合成结果存入知识库。
```

---

## 6. 需求清单

- **SYNTH-001**: 指定主题合成 — 足够记忆时返回 status: "ready" 和候选列表
- **SYNTH-002**: 数量不足 — 记忆数低于阈值时返回 status: "insufficient"
- **SYNTH-003**: 自动模式 — 不指定 --topic 时自动选择最大主题簇
- **SYNTH-004**: 去重检测 — 高度重复的记忆对出现在 duplicates 中
- **SYNTH-005**: 空库处理 — 无记忆时输出清晰提示
- **SYNTH-006**: Markdown 输出 — 含表格和合成建议
- **SYNTH-007**: open-mem 不可用 — 错误提示并退出码 1
- **SYNTH-008**: 相关度过滤 — `--relevance-threshold` 参数过滤 open-mem 搜索结果中评分低于阈值的无关记忆

---

## 7. 测试要求

### 7.1 单元测试覆盖

| 测试模块 | 测试内容 | 覆盖率要求 |
|---------|---------|-----------|
| `test_cli.py` | 参数解析、输出格式、错误处理 | 100% |
| `test_synthesis.py` | 搜索逻辑、去重检测、阈值判断、自动主题选择 | 100% |
| `test_integration.py` | 使用真实 open-mem（或 mock）端到端验证 | 90% |

### 7.2 测试用例

1. **指定主题合成**：预置 6 条"微服务"相关记忆，验证返回 6 条候选
2. **数量不足**：仅 3 条相关记忆，返回 status: "insufficient"
3. **自动模式**：不指定 --topic 时自动选择记忆数最多的主题
4. **去重检测**：预置一对相似度 0.95 的记忆，验证出现在 duplicates 中
5. **空库处理**：无记忆时输出清晰提示
6. **Markdown 输出**：含表格和合成建议
7. **open-mem 不可用**：错误提示并退出码 1

---

## 8. 测试映射

| 编号 | 测试函数 |
|------|---------|
| SYNTH-001 | `test_end_to_end_with_topic` |
| SYNTH-002 | `test_end_to_end_insufficient`, `test_synthesize_with_topic_insufficient`, `test_synthesize_without_topic_insufficient` |
| SYNTH-003 | `test_auto_select_topic_selects_largest_cluster`, `test_auto_select_topic_insufficient` |
| SYNTH-004 | `test_end_to_end_with_duplicates`, `test_duplicate_in_result`, `test_detect_duplicates_identical` |
| SYNTH-005 | `test_empty_library`, `test_compute_similarities_empty`, `test_detect_duplicates_empty` |
| SYNTH-006 | `test_markdown_output_from_cli`, `test_output_markdown_ready`, `test_output_markdown_insufficient`, `test_output_markdown_with_duplicates` |
| SYNTH-007 | `test_cli_open_mem_not_found`, `test_fetch_memories_not_found`, `test_synthesize_with_topic_error` |
| SYNTH-008 | `test_fetch_memories_relevance_filter`, `test_cli_relevance_threshold` |

---

## 9. 交付物清单

| 文件 | 项目路径 | 说明 |
|------|---------|------|
| `cli.py` | `src/dierdanao/knowledge_synthesis/cli.py` | CLI 入口，typer 实现 |
| `synthesis.py` | `src/dierdanao/knowledge_synthesis/synthesis.py` | 搜索聚合、去重检测、自动主题选择逻辑 |
| `SKILL.md` | `src/dierdanao/skills/knowledge-synthesis/SKILL.md` | AI Agent Skill 文件 |
| `tests/` | `tests/test_knowledge_synthesis/` | 单元测试与集成测试（test_cli.py、test_synthesis.py、test_integration.py） |

---

## 10. 验收标准

- `knowledge-synthesis --topic "微服务" --output json` 返回合法 JSON，含 candidates 和 status
- 候选记忆按时间降序排列
- 高度重复记忆出现在 duplicates 中
- 记忆数不足时 status 为 insufficient 并有 message
- 自动模式能正确选择最大主题簇
- `--output markdown` 生成含表格和合成建议的报告
- 无任何网络请求
- 错误场景有明确提示
