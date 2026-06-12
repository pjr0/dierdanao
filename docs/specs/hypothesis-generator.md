---
name: hypothesis-generator
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# hypothesis-generator

## 1. 项目概述

### 1.1 使命定义

通用假设生成工具。一个无 LLM 依赖的命令行工具，基于 open-mem 记忆库中的已有知识，通过规则和模式识别生成可验证的假设命题，为 AI Agent 提供"可能成立的新观点"清单及推导依据。

### 1.2 核心目标

- **激发新知**：从已有知识中推导出尚未被记录的可能性
- **规则驱动**：基于逻辑规则而非随机猜测，每条假设附带推导依据
- **可验证性**：输出的假设均可被证实或证伪，避免空泛
- **完全本地**：只依赖 open-mem，零外部调用

### 1.3 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 编程语言 | Python 3.10+ | 与 open-mem 一致 |
| CLI 框架 | typer | 轻量、AI 友好 |
| 数据源 | subprocess.run | 调用 open-mem search/list 获取记忆 |
| 推理规则 | 内置规则引擎 | 纯逻辑推导，无外部依赖 |
| 相似度计算 | TF-IDF + 余弦相似度 | 用于发现可类比迁移的记忆 |
| LLM 调用 | 无 | 完全由 AI Agent 推理替代 |

---

## 2. 核心功能规格

### 2.1 工作流程

1. 接收用户输入的目标主题（可选），或自动扫描整个记忆库
2. 调用 open-mem search 获取最相关的已有记忆；若未指定主题则拉取全量
3. 对检索到的记忆应用内置推理规则生成假设
4. 每条假设附带：推导规则名称、依赖记忆、推导逻辑、可验证性提示
5. 去重：移除表述高度相似的假设
6. 按新颖度排序输出，不评估假设的正确性或可行性

### 2.2 内置推理规则

| 规则 | 逻辑 | 示例 |
|------|------|------|
| 类比迁移 | 若 A 领域的方法 X 有效，类似领域 B 可能也适用 X | "Saga 在微服务中有效 → Serverless 也可用 Saga？" |
| 因果倒置 | 若记录 A→B，则反过来思考 B→A | "数据库拆分导致事务复杂 → 事务复杂性限制了拆分粒度？" |
| 趋势外推 | 若趋势在增强，推测其进一步发展 | "容器化比例升高 → 非容器化可能被淘汰？" |
| 对立补全 | 存在 A 的观点则生成对立面 | "微服务有优点 → 小型项目可能弊大于利" |
| 空白反推 | gap-detector 发现空白 → 假设填补的关键内容 | "容器安全空白 → 镜像扫描是第一步" |
| 组合创新 | 两个无关记忆结合生成新观点 | "知识图谱 + 向量检索 → 混合检索" |

每条规则可通过 `--rules` 选择性启用，或通过环境变量 `HYPOTHESIS_RULES_FILE` 自定义 JSON 规则文件覆盖。

---

## 3. CLI 接口定义

### 3.1 命令

```bash
hypothesis-generator [OPTIONS]
```

### 3.2 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--topic` | str | 目标主题关键词 | 自动扫描全库 |
| `--rules` | str | 启用的规则列表，逗号分隔 | 全部启用 |
| `--max-hypotheses` | int | 最大生成假设数 | 10 |
| `--search-k` | int | 搜索时返回的记忆数 | 15 |
| `--novelty-threshold` | float | 新颖度阈值，假设与已有记忆相似度低于此值才输出 | 0.7 |
| `--output` | str | 输出格式：json 或 markdown | json |
| `--open-mem-path` | str | open-mem 可执行文件路径 | open-mem |

### 3.3 输出格式

#### JSON 输出

```json
{
  "topic": "微服务数据库",
  "total_hypotheses": 4,
  "hypotheses": [
    {
      "id": "hyp_001",
      "statement": "Saga 模式可能适用于 Serverless 架构中的分布式事务",
      "rule": "类比迁移",
      "basis": [{"memory_id": "mem_002", "content_preview": "Saga 适合最终一致性场景"}],
      "reasoning": "Saga 在微服务中有效，Serverless 也具有分布式特征",
      "verifiability": "搜索 Serverless Saga 案例"
    }
  ]
}
```

#### Markdown 输出

```markdown
## 💡 假设生成报告

| # | 假设 | 规则 | 依据 | 如何验证 |
|:---|:---|:---|:---|:---|
| 1 | Saga 适用于 Serverless | 类比迁移 | Saga 适合最终一致性 | 搜索案例 |
| 2 | 小型项目微服务弊大于利 | 对立补全 | 微服务优点 | 查找实践报告 |
```

---

## 4. 配置与环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPEN_MEM_PATH` | open-mem 可执行文件路径 | open-mem |
| `HYPOTHESIS_RULES_FILE` | 自定义推理规则 JSON 文件路径 | 内建默认规则库 |

---

## 5. AI Agent 分析指引

1. **筛选假设**：阅读全部假设，选出最值得探索的 1-2 条，优先选择新颖度高且可验证的
2. **规划验证**：针对选中的假设设计验证路径（搜索资料/设计实验/请教专家/构建原型）
3. **记录结果**：验证后将结论（证实/证伪/待定）通过 `open-mem add` 存入知识库
4. **不调用任何外部 API**

---

## 6. 需求清单

- **HYPO-001**: 类比迁移规则 — 两条不同领域记忆生成迁移假设
- **HYPO-002**: 对立补全规则 — 优点记忆能生成反面假设
- **HYPO-003**: 推理规则过滤 — `--rules` 仅输出指定规则的假设
- **HYPO-004**: 新颖度过滤 — `--novelty-threshold` 正确过滤
- **HYPO-005**: 空库处理 — 无记忆时输出提示
- **HYPO-006**: Markdown 输出 — 含表格和验证提示
- **HYPO-007**: open-mem 不可用 — 错误提示并退出码 1

---

## 7. 测试映射

| 编号 | 测试函数 |
|------|---------|
| HYPO-001 | `test_analogy_transfer_generates_hypothesis` |
| HYPO-002 | `test_opposite_completion_positive_to_negative` |
| HYPO-003 | `test_rules_filter` |
| HYPO-004 | `test_novelty_threshold_filters` |
| HYPO-005 | `test_empty_memory_list` |
| HYPO-006 | `test_output_markdown`, `test_markdown_output_contains_hypotheses` |
| HYPO-007 | `test_open_mem_not_found` |

---

## 8. 验收标准

- hypothesis-generator --topic "微服务" --output json 返回合法 JSON，含 hypotheses 数组
- 每条假设包含 statement、rule、basis、reasoning、verifiability
- `--rules` 正确过滤推理规则
- `--novelty-threshold` 过滤生效
- `--output markdown` 生成含表格和验证提示的报告
- 无任何网络请求
- 错误场景有明确提示
