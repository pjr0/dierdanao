---
name: knowledge-linker
version: 2.0.0
status: stable
last_updated: 2026-06-13
---

# knowledge-linker

核心定位：一个无 LLM 依赖的轻量语义记忆查询器，为 AI Agent 提供候选关联记忆，由 AI Agent 自主完成关联分析与洞察生成。

> 版本 2.0 变更：移除 LLM 调用与分析功能，改为纯查询 + 为 AI Agent 提供分析指引。

## 1. 项目概述

### 1.1 使命定义

knowledge-linker 是一个无 LLM 依赖的命令行工具，专注于从 open-mem 本地记忆库中检索与给定文本语义相近的记忆。它不分析关系，不生成洞察，只返回最相关的记忆条目。所有后续的知识关联分析、关系判断、链接建议均由调用方（AI Agent）通过其内置推理能力完成。

### 1.2 核心目标

- **极简**：零外部 AI 调用，只做查询
- **解耦**：与具体分析逻辑完全分离，可被任何工具或脚本使用
- **精准传递上下文**：为 AI Agent 提供足够的相关记忆和元数据，使其能够自主分析
- **完全本地**：只依赖本地的 open-mem，数据不出设备

### 1.3 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 编程语言 | Python 3.10+ | 与 open-mem 一致 |
| CLI 框架 | typer | 轻量、自动文档、AI 友好 |
| 子进程调用 | subprocess.run | 调用 open-mem search CLI |
| LLM 调用 | 无 | 完全由 AI Agent 内建推理替代 |

### 1.4 去分析化设计

- 不包含 LLM 调用：无 API 密钥、模型、prompt 相关配置
- 不输出关系标签或理由：输出结果中仅有 memory_id、content、similarity、metadata 字段
- 链接建议交由 AI Agent：Skill 内包含分析指导，Agent 根据返回的记忆自行推理关系

---

## 2. 核心功能规格

### 2.1 工作流程

1. 接收用户输入的新知识文本
2. 调用 `open-mem search "<新知识文本>" --top-k <N> --json` 获取语义相近的已有记忆
3. 根据 `--threshold` 过滤低分记忆
4. 按指定格式（JSON / Markdown）输出候选记忆列表，附带每条记忆的 ID、内容、相似度及元数据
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
| `--fuzzy-threshold` | float | 强相关阈值，分数 >= 此值标记为 strong，介于 threshold 和此值之间标记为 weak | 0.80 |
| `--output` | str | 输出格式：json 或 markdown | json |
| `--open-mem-path` | str | open-mem 可执行文件路径 | open-mem |
| `--include-metadata` | flag | 在输出中包含元数据字段 | False |

已移除参数：`--model`, `--api-key`, `--base-url`, `--dry-run`（因无 LLM 调用）

### 3.3 输出格式

#### JSON 输出 (`--output json`)

```json
{
  "source": "我们正在从单体架构迁移到微服务，数据库拆分是最大挑战",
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

#### Markdown 输出 (`--output markdown`)

```markdown
## 相关记忆查询

**查询内容**: 我们正在从单体架构迁移到微服务，数据库拆分是最大挑战

| 相似度 | 记忆 ID | 内容摘要 |
|:---|:---|:---|
| 0.87 | mem_abc123 | 微服务架构中，每个服务有自己独立的数据库 |
| 0.73 | mem_def456 | 分布式事务的 Saga 模式适合最终一致性场景 |

> **提示**：请基于以上记忆，自行分析它们与新知识的关系（如相似、补充、矛盾、因果等），并生成建议的双向链接。
```

当 `--include-metadata` 启用时，Markdown 表格增加元数据列；JSON 每条匹配项包含 `metadata` 字段。

---

## 4. 配置与环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPEN_MEM_PATH` | open-mem 可执行文件路径 | open-mem |

仅此一个，无需任何 LLM 相关密钥。

---

## 5. AI Agent 分析指引

### 5.1 Skill 命令映射

- 查询: `command("knowledge-linker '<新知识>' --output json")`
- 简洁查看: `command("knowledge-linker '<新知识>' --output markdown --top-k 3")`

### 5.2 分析步骤

1. **接收查询结果**：解析返回的 JSON，提取 `matches` 数组
2. **评估相似度**：优先关注 `similarity >= 0.75` 的记忆，0.65-0.75 作为弱相关参考
3. **自行判断关系**：阅读每条匹配记忆的内容，与新知识对比，推断二者属于以下哪种关系：
   - **相似** — 表达相近的观点或事实
   - **补充** — 新知识扩展或细化了已有知识
   - **矛盾** — 观点或事实存在冲突
   - **因果** — 已有知识是背景或原因，新知识是结果或发展
   - **实践应用** — 已有知识是理论，新知识是实践案例
4. **生成建议链接**：若匹配记忆的元数据中包含 `title`，使用 `[[title]]` 格式；若无标题，截取记忆内容的前 50 个字符作为链接文本；向用户展示连接关系并询问是否将链接写入笔记
5. **不调用任何外部 API 进行分析**，完全使用你自身的推理能力

### 5.3 示例对话

用户："帮我分析这条知识和什么相关：我们正在从单体架构迁移到微服务"

- 调用 `knowledge-linker` 获得匹配记忆
- 回复用户："发现 2 条高度相关记忆：
  1. [[微服务数据库设计]] (相似度 0.87) —— 这是理论说明，你们现在做的正是它的实践，关系是**实践应用**。
  2. [[分布式事务 Saga]] (相似度 0.73) —— 拆分数据库后的事务挑战与此直接相关，关系是**因果**。
  建议在笔记中添加这两个双向链接。"

---

## 6. 需求清单

- **LINK-001**: 正常查询 — 输入文本，返回包含 `matches` 数组的合法 JSON
- **LINK-002**: 阈值过滤 — `--threshold` 只返回高于阈值的记忆
- **LINK-003**: Markdown 输出 — 包含表格和提示语，不含分析结论
- **LINK-004**: open-mem 不可用 — 错误提示并退出码 1
- **LINK-005**: 空结果 — 无匹配或全部低于阈值时不崩溃
- **LINK-006**: fuzzy-threshold — 自定义 `--fuzzy-threshold` 区分 strong/weak 标签，JSON 中对应 `strength` 字段

---

## 7. 测试映射

| 编号 | 测试函数 |
|------|---------|
| LINK-001 | `test_normal_query_json` |
| LINK-002 | `test_threshold_filter`, `test_high_threshold_no_results` |
| LINK-003 | `test_output_markdown`, `test_output_markdown_no_analysis` |
| LINK-004 | `test_search_error`, `test_open_mem_search_error` |
| LINK-005 | `test_empty_results` |
| LINK-006 | `test_fuzzy_threshold_custom` |

---

## 8. 测试要求

### 8.1 单元测试

| 测试模块 | 测试内容 | 覆盖率要求 |
|---------|---------|-----------|
| `test_cli.py` | 参数解析、--threshold 过滤、JSON/Markdown 输出 | 100% |
| `test_integration.py` | 调用真实 open-mem（或 mock），验证子进程调用和结果解析 | 90% |

### 8.2 测试用例

1. **正常查询**：输入文本，返回包含 `matches` 数组的 JSON
2. **阈值过滤**：`--threshold 0.9` 时只返回分数 >= 0.9 的记忆
3. **Markdown 输出**：包含表格和提示语
4. **open-mem 不可用**：给出清晰错误提示并退出码 1
5. **空结果**：无记忆匹配或全部低于阈值时，返回空 matches 数组或提示，不崩溃

---

## 9. 交付物清单

| 文件 | 项目路径 | 说明 |
|------|---------|------|
| `cli.py` | `src/dierdanao/knowledge_linker/cli.py` | CLI 入口，typer 实现 |
| `SKILL.md` | `src/dierdanao/skills/knowledge-linker/SKILL.md` | 内嵌完整分析指引的 AI Agent Skill 文件 |
| `tests/` | `tests/test_knowledge_linker/` | 单元测试与集成测试 |

---

## 10. 验收标准

- `knowledge-linker "测试文本" --output json` 返回合法 JSON，包含 `matches` 数组
- 每条 match 至少包含 memory_id、content、similarity，无 `relation` 或 `reason` 字段
- `--threshold` 参数正确过滤低分记忆
- `--output markdown` 生成可读表格，且不包含分析结论
- 无任何网络请求发生（除调用本地 open-mem 子进程外）
- 当 open-mem 未安装或出错时，输出人类可读的错误信息
