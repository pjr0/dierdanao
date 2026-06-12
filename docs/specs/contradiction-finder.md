---
name: contradiction-finder
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# contradiction-finder

核心定位：一个无 LLM 依赖的命令行工具，扫描 open-mem 记忆库，通过语义相似度和对立规则识别可能存在的逻辑矛盾，为 AI Agent 提供矛盾对清单及证据，由 AI Agent 完成最终的矛盾判定与调和建议。

## 1. 项目概述

### 1.1 使命定义

contradiction-finder 是一个矛盾检测扫描器。它不调用任何外部 AI，只通过 open-mem list 获取全部记忆，在本地计算记忆间的语义相似度，并结合可配置的对立词库、否定模式、元数据对立标记，筛选出"高度相似但内容可能冲突"的记忆对。输出的矛盾报告仅包含候选矛盾及证据，不做出最终"是矛盾"的判断，所有后续推理交由 AI Agent。

### 1.2 核心目标

- **发现冲突**：找出记忆中可能相互矛盾的观点或事实
- **证据驱动**：提供具体的对立词、否定词、相似度等客观证据
- **规则可扩展**：对立词库可通过配置文件自定义
- **完全本地**：只读取本地 open-mem 数据，计算均在本地完成

### 1.3 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 编程语言 | Python 3.10+ | 与 open-mem 一致 |
| CLI 框架 | typer | 轻量、AI 友好 |
| 数据源 | subprocess.run | 调用 open-mem list --json 获取全量记忆 |
| 相似度计算 | sklearn.metrics.pairwise.cosine_similarity + TF-IDF 向量 | 纯本地矩阵运算，高效 |
| 对立检测 | 内置对立词典 + 否定模式正则 | 可配置，无额外依赖 |
| LLM 调用 | 无 | 完全由 AI Agent 内建推理替代 |

---

## 2. 核心功能规格

### 2.1 工作流程

1. 调用 `open-mem list --json` 获取全部记忆及其内容与元数据
2. 将每条记忆文本进行 TF-IDF 向量化，构建余弦相似度矩阵
3. 筛选相似度高于 `--similarity-threshold` 的记忆对：
   - **默认值**：0.75
   - **CJK 自动适配**：若超过 50% 的记忆包含中文字符，阈值自动降至 0.10（因 TF-IDF char_wb 对中文的相似度远低于英文）
   - **显式覆盖**：用户通过 `--similarity-threshold` 显式指定值时，不触发自动适配
4. 对每一对候选，检测对立证据：
   - **关键词对立**：在记忆 A、B 的关键词中，出现内建对立词对（如"优点/缺点"、"支持/反对"、"单体/微服务"等）
   - **否定模式**：记忆 A 中包含否定词（如"不是"、"错误"、"不应该"）且记忆 B 中相同位置的语义呈现肯定形式（简化规则：若 A 出现否定词而 B 不出现，且相似度极高）
   - **元数据冲突**：若记忆的元数据包含 `stance` 或 `viewpoint` 字段且值相反（如 positive vs negative）
5. 汇总所有候选矛盾，按相似度降序排列，输出结构化报告
6. 不进行任何最终矛盾判定

### 2.2 矛盾证据类型

| 证据类型 | 含义 | 报告示例 |
|---------|------|---------|
| 对立关键词 | 两条记忆的关键词直接对立 | "单体架构" vs "微服务架构" |
| 否定词 | 一条记忆包含对另一条关键概念的否定 | 记忆 A："单体数据库很方便"，记忆 B："单体数据库不应被采用" |
| 元数据冲突 | 同主题记忆的 `stance` 字段相反 | 同主题"数据库拆分"，元数据中 stance 分别为 pro 和 con |

### 2.3 内置对立词库（默认）

以 JSON 文件形式内建在项目中，支持通过 `--dictionary` 替换：

```json
{
  "对立概念": [
    ["单体", "微服务"],
    ["共享数据库", "独立数据库"],
    ["最终一致性", "强一致性"],
    ["同步", "异步"],
    ["赞成", "反对"],
    ["优点", "缺点"],
    ["应该", "不应该"]
  ],
  "否定模式词": [
    "不是", "错误", "不应", "避免", "摒弃", "不要", "没有", "并非"
  ]
}
```

---

## 3. CLI 接口定义

### 3.1 命令

```bash
contradiction-finder [OPTIONS]
```

### 3.2 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--similarity-threshold` | float | 语义相似度下限，只检测高于此值的对 | 0.75 |
| `--output` | str | 输出格式：json 或 markdown | json |
| `--open-mem-path` | str | open-mem 可执行文件路径 | open-mem |
| `--dictionary` | str | 自定义对立词库文件路径（JSON 格式） | 内建默认词库 |
| `--max-pairs` | int | 最大返回矛盾对数量 | 20 |
| `--json` | flag | 强制 JSON 输出 | False |

### 3.3 输出格式

#### JSON 输出

```json
{
  "scan_time": "2026-05-15T16:00:00Z",
  "total_memories": 12,
  "similarity_threshold": 0.75,
  "contradictions": [
    {
      "memory_a": {
        "id": "mem_001",
        "content_preview": "单体应用共享数据库，跨表 JOIN 很方便",
        "keywords": ["单体", "共享数据库", "JOIN"]
      },
      "memory_b": {
        "id": "mem_002",
        "content_preview": "微服务架构应该避免共享数据库",
        "keywords": ["微服务", "避免", "共享数据库"]
      },
      "similarity": 0.83,
      "evidence": [
        {
          "type": "对立关键词",
          "detail": "关键概念 '共享数据库' 在一方被肯定（方便），另一方被否定（避免）"
        }
      ]
    }
  ]
}
```

#### Markdown 输出

```markdown
## 潜在矛盾报告

**扫描时间**: 2026-05-15T16:00:00Z  
**总记忆数**: 12 | **相似度阈值**: 0.75

### 发现的矛盾对

| # | 记忆 A | 记忆 B | 相似度 | 证据 |
|:---|:---|:---|:---|:---|
| 1 | 单体应用共享数据库... | 微服务架构应该避免... | 0.83 | 对立关键词：'共享数据库' 被肯定 vs 被否定 |
| 2 | Saga 保证最终一致性... | 最终一致性可能引发异常... | 0.79 | 否定词：'保证' vs '可能引发异常' |

> **提示**：以上为机器识别的潜在矛盾，请结合上下文判断它们是否构成真正的逻辑冲突。
```

---

## 4. 配置与环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPEN_MEM_PATH` | open-mem 可执行文件路径 | open-mem |
| `CONTRADICTION_DICTIONARY` | 自定义对立词库 JSON 文件路径 | 内建默认词库 |

无 LLM 相关配置。

---

## 5. AI Agent 分析指引

### 5.1 Skill 命令映射

- 全库扫描: `command("contradiction-finder --output json")`
- 快速查看: `command("contradiction-finder --output markdown --similarity-threshold 0.8")`

### 5.2 分析步骤

1. **解读矛盾报告**：每条矛盾对包含 memory_a、memory_b、相似度、证据列表。相似度越高，且证据具体（如明确的对立关键词），越可能是真实矛盾
2. **判定矛盾真伪**：阅读记忆 A 和 B 的完整内容（通过 `open-mem search` 获取），判断它们是否在同一语境下冲突，还是不同场景下的合理差异。例："共享数据库很方便"可能是单体场景，而"微服务应避免共享数据库"是微服务场景，两者可能不构成真正矛盾
3. **处理建议**：若确认为矛盾，询问用户希望采纳哪一方，或记录为"争议待解决"；若为伪矛盾，建议为两条记忆添加上下文备注
4. **不调用任何外部 API**，完全使用你自身的推理能力

### 5.3 示例对话

用户："检查我的知识库有没有自相矛盾的地方"

- 调用 `contradiction-finder`
- 回复用户："发现 2 处潜在矛盾：
  1. '单体应用共享数据库很方便' vs '微服务架构应该避免共享数据库' (相似度 0.83) —— 这可能是不同架构场景下的合理差异，并非真正矛盾。建议为两条笔记分别标注【单体】和【微服务】语境。
  2. 'Saga 保证最终一致性' vs '最终一致性可能引发异常' (相似度 0.79) —— 一个强调优点，一个指出风险，构成观点互补而非冲突。建议合并为一条全面的分析笔记。"

---

## 6. 需求清单

- **CONTR-001**: 对立关键词检测 — 预置一对含对立词的记忆，能检测出矛盾
- **CONTR-002**: 否定模式检测 — 一条肯定记忆和一条否定记忆，能检测出否定模式
- **CONTR-003**: 相似度过滤 — 设置高阈值时只返回超过阈值的矛盾对
- **CONTR-004**: 自定义词库 — 指定外部词典文件，覆盖内建对立词
- **CONTR-005**: 空库处理 — 记忆为空时输出提示，不崩溃
- **CONTR-006**: 无矛盾时 — 返回空矛盾列表
- **CONTR-007**: Markdown 输出 — 生成包含表格和提示的报告
- **CONTR-008**: open-mem 不可用 — 错误提示并退出码 1
- **CONTR-009**: 中文文本支持 — 中文记忆的关键词提取使用字 ngram 而非整句 token，CJK 记忆超半时自动降低相似度阈值至 0.10
- **CONTR-010**: 非 IT 领域词典 — 内建词典包含通用和社会科学对立概念，不仅限于 IT 领域

---

## 7. 测试映射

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
| CONTR-009 | `test_extract_keywords_chinese`, `test_scan_chinese_memories` |
| CONTR-010 | `test_extended_dictionary_has_general_concepts` |

---

## 8. 测试要求

### 8.1 单元测试

| 测试模块 | 测试内容 | 覆盖率要求 |
|---------|---------|-----------|
| `test_cli.py` | 参数解析、输出格式、错误处理 | 100% |
| `test_contradiction.py` | 对立词库加载、关键词对立检测、否定模式检测、元数据冲突 | 100% |
| `test_integration.py` | 使用真实 open-mem（或 mock）端到端验证 | 90% |

### 8.2 测试用例

1. **对立关键词检测**：预置一对含对立词的记忆，验证能被检测
2. **否定模式检测**：预置一条肯定和一条否定记忆，验证识别
3. **相似度过滤**：设置高阈值（如 0.9），仅返回极相似且矛盾的对
4. **自定义词库**：指定外部词典文件，验证覆盖了自定义对立词
5. **空库处理**：记忆为空时输出提示
6. **无矛盾时**：返回空矛盾列表
7. **Markdown 输出**：生成包含表格和提示的报告
8. **open-mem 不可用**：错误提示并退出码 1

---

## 9. 交付物清单

| 文件 | 项目路径 | 说明 |
|------|---------|------|
| `cli.py` | `src/dierdanao/contradiction_finder/cli.py` | CLI 入口，typer 实现 |
| `contradiction.py` | `src/dierdanao/contradiction_finder/contradiction.py` | 矛盾检测核心逻辑（相似度矩阵、证据收集） |
| `dictionary.py` | `src/dierdanao/contradiction_finder/dictionary.py` | 内建对立词库管理 |
| `models.py` | `src/dierdanao/contradiction_finder/models.py` | 数据模型（Memory, Contradiction, Evidence） |
| `SKILL.md` | `src/dierdanao/skills/contradiction-finder/SKILL.md` | AI Agent Skill 文件 |
| `tests/` | `tests/test_contradiction_finder/` | 单元测试与集成测试 |

---

## 10. 验收标准

- `contradiction-finder --output json` 返回合法 JSON，包含 `contradictions` 数组
- 每条 contradiction 包含 memory_a、memory_b、similarity、evidence
- 对立关键词和否定模式被正确识别
- `--similarity-threshold` 过滤生效
- `--dictionary` 可加载外部词库
- `--output markdown` 生成含表格的报告
- 无任何网络请求
- 错误场景（open-mem 不可用、空库）有明确提示
