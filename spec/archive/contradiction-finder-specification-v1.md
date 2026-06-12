contradiction-finder 通用知识矛盾检测工具 — 开发规格书 (SPEC v1.0)

文档版本: v1.0
核心定位: 一个无 LLM 依赖的命令行工具，扫描 open-mem 记忆库，通过语义相似度和对立规则识别可能存在的逻辑矛盾，为 OpenCode 提供矛盾对清单及证据，由 OpenCode 完成最终的矛盾判定与调和建议。

---

1. 项目概述

1.1 使命定义

contradiction-finder 是一个矛盾检测扫描器。它不调用任何外部 AI，只通过 open-mem list 获取全部记忆，在本地计算记忆间的语义相似度，并结合可配置的对立词库、否定模式、元数据对立标记，筛选出"高度相似但内容可能冲突"的记忆对。输出的矛盾报告仅包含候选矛盾及证据，不做出最终"是矛盾"的判断，所有后续推理交由 OpenCode。

1.2 核心目标

· 发现冲突：找出记忆中可能相互矛盾的观点或事实
· 证据驱动：提供具体的对立词、否定词、相似度等客观证据
· 规则可扩展：对立词库可通过配置文件自定义
· 完全本地：只读取本地 open-mem 数据，计算均在本地完成

---

2. 技术选型

组件 选型 理由
编程语言 Python 3.10+ 与 open-mem 一致
CLI 框架 typer 轻量、AI 友好
数据源 subprocess.run 调用 open-mem list --json 获取全量记忆
相似度计算 sklearn.metrics.pairwise.cosine_similarity + TF-IDF 向量 纯本地矩阵运算，高效
对立检测 内置对立词典 + 否定模式正则 可配置，无额外依赖
LLM 调用 无 完全由 OpenCode 内建推理替代

---

3. 核心功能规格

3.1 工作流程

1. 调用 open-mem list --json 获取全部记忆及其内容与元数据。
2. 将每条记忆文本进行 TF-IDF 向量化，构建余弦相似度矩阵。
3. 筛选相似度高于 --similarity-threshold（默认 0.75）的记忆对。
4. 对每一对候选，检测对立证据：
   · 关键词对立：在记忆 A、B 的关键词中，出现内建对立词对（如"优点/缺点"、"支持/反对"、"单体/微服务"等）。
   · 否定模式：记忆 A 中包含否定词（如"不是"、"错误"、"不应该"）且记忆 B 中相同位置的语义呈现肯定形式（简化规则：若 A 出现否定词而 B 不出现，且相似度极高）。
   · 元数据冲突：若记忆的元数据包含 stance 或 viewpoint 字段且值相反（如 positive vs negative）。
5. 汇总所有候选矛盾，按相似度降序排列，输出结构化报告。
6. 不进行任何最终矛盾判定。

3.2 矛盾证据类型

证据类型 含义 报告示例
对立关键词 两条记忆的关键词直接对立 "单体架构" vs "微服务架构"
否定词 一条记忆包含对另一条关键概念的否定 记忆 A："单体数据库很方便"，记忆 B："单体数据库不应被采用"
元数据冲突 同主题记忆的 stance 字段相反 同主题"数据库拆分"，元数据中 stance 分别为 pro 和 con

---

4. CLI 接口定义

4.1 命令

```bash
contradiction-finder [OPTIONS]
```

4.2 参数

参数 类型 说明 默认值
--similarity-threshold float 语义相似度下限，只检测高于此值的对 0.75
--output str 输出格式：json 或 markdown json
--open-mem-path str open-mem 可执行文件路径 open-mem
--dictionary str 自定义对立词库文件路径（JSON 格式） 内建默认词库
--max-pairs int 最大返回矛盾对数量 20
--json flag 强制 JSON 输出 False

4.3 输出格式

JSON 输出:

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

Markdown 输出:

```markdown
## ⚠️ 潜在矛盾报告

**扫描时间**: 2026-05-15T16:00:00Z  
**总记忆数**: 12 | **相似度阈值**: 0.75

### 发现的矛盾对

| # | 记忆 A | 记忆 B | 相似度 | 证据 |
|:---|:---|:---|:---|:---|
| 1 | 单体应用共享数据库... | 微服务架构应该避免... | 0.83 | 对立关键词：'共享数据库' 被肯定 vs 被否定 |
| 2 | Saga 模式保证最终一致性... | 最终一致性可能引发业务异常... | 0.79 | 否定词：'保证' vs '可能引发异常' |

> 💡 **提示**：以上为机器识别的潜在矛盾，请结合上下文判断它们是否构成真正的逻辑冲突，并考虑如何调和或记录为对立观点。
```

---

5. 内置对立词库（默认）

以 JSON 文件形式内建在项目中，并支持通过 --dictionary 替换：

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

6. 为 OpenCode 提供的分析指引（Skill 内嵌）

```markdown
---
name: contradiction-finder
description: 扫描本地记忆库，识别潜在的知识矛盾，不调用外部 LLM
version: 1.0.0
---

# contradiction-finder

## 命令
- 全库扫描: `command("contradiction-finder --output json")`
- 快速查看: `command("contradiction-finder --output markdown --similarity-threshold 0.8")`

## 分析指引（由 OpenCode 执行）

1. **解读矛盾报告**：
   - 每条矛盾对包含 `memory_a`、`memory_b`、相似度、证据列表。
   - 相似度越高，且证据具体（如明确的对立关键词），越可能是真实矛盾。
2. **判定矛盾真伪**：
   - 阅读记忆 A 和 B 的完整内容（通过 `open-mem search` 获取），判断它们是否在同一语境下冲突，还是不同场景下的合理差异。
   - 例如，"共享数据库很方便"可能是在描述单体场景，而"微服务应避免共享数据库"是面向微服务，两者可能不构成真正矛盾，而是不同架构的设计原则。
3. **处理建议**：
   - 若确认为矛盾：询问用户希望采纳哪一方，或建议记录为"争议待解决"。
   - 若为伪矛盾：建议为两条记忆添加上下文备注，避免未来再次误报。
4. **不调用任何外部 API**，完全使用你自身的推理能力。

## 示例对话
用户："检查我的知识库有没有自相矛盾的地方"
→ 调用 `contradiction-finder`。
→ 回复用户："发现 2 处潜在矛盾：
1. '单体应用共享数据库很方便' vs '微服务架构应该避免共享数据库' (相似度 0.83) —— 这可能是不同架构场景下的合理差异，并非真正矛盾。建议为两条笔记分别标注【单体】和【微服务】语境。
2. 'Saga 保证最终一致性' vs '最终一致性可能引发异常' (相似度 0.79) —— 一个强调优点，一个指出风险，构成观点互补而非冲突。建议合并为一条全面的分析笔记。"
```

---

7. 配置与环境变量

变量名 说明 默认值
OPEN_MEM_PATH open-mem 可执行文件路径 open-mem
CONTRADICTION_DICTIONARY 自定义对立词库 JSON 文件路径 内建默认词库

无 LLM 相关配置。

---

8. 测试要求

8.1 单元测试

测试模块 测试内容 覆盖率要求
test_cli.py 参数解析、输出格式、错误处理 100%
test_contradiction.py 对立词库加载、关键词对立检测、否定模式检测、元数据冲突 100%
test_integration.py 使用真实 open-mem（或 mock）端到端验证 90%

8.2 测试用例

1. 对立关键词检测：预置一对含对立词的记忆，验证能被检测。
2. 否定模式检测：预置一条肯定和一条否定记忆，验证识别。
3. 相似度过滤：设置高阈值（如 0.9），仅返回极相似且矛盾的对。
4. 自定义词库：指定外部词典文件，验证覆盖了自定义对立词。
5. 空库处理：记忆为空时输出提示。
6. 无矛盾时：返回空矛盾列表。
7. Markdown 输出：生成包含表格和提示的报告。
8. open-mem 不可用：错误提示并退出码 1。

---

9. 交付物清单

文件 说明
contradiction_finder/cli.py CLI 入口，typer 实现
contradiction_finder/contradiction.py 矛盾检测核心逻辑（相似度矩阵、证据收集）
contradiction_finder/dictionary.py 内建对立词库管理
pyproject.toml 项目元数据与依赖声明
SKILL.md 内嵌分析指引的 OpenCode Skill 文件
tests/ 单元测试与集成测试
README.md 安装、用法、示例

---

10. 验收标准

· contradiction-finder --output json 返回合法 JSON，包含 contradictions 数组。
· 每条 contradiction 包含 memory_a、memory_b、similarity、evidence。
· 对立关键词和否定模式被正确识别（通过测试用例验证）。
· --similarity-threshold 过滤生效。
· --dictionary 可加载外部词库。
· --output markdown 生成含表格的报告。
· 无任何网络请求。
· 错误场景（open-mem 不可用、空库）有明确提示。
· 在 macOS / Linux / Windows WSL2 上通过全部测试。

---
> **测试覆盖差距（2026-06-12 审核）**
>
> | 优先级 | 缺口 | 说明 |
> |--------|------|------|
> | P2 | `--similarity-threshold` 未在 CLI 层测试 | 只在函数层 `test_scan_similarity_threshold_filters` 测试 |
> | P2 | `--dictionary` 未在 CLI 层测试 | 只在函数层测试 |
> | P2 | `--max-pairs` 未在 CLI 层测试 | 只在函数层 `test_scan_max_pairs` 测试 |
>