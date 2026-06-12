hypothesis-generator 通用假设生成工具 — 开发规格书 (SPEC v1.0)

文档版本: v1.0
核心定位: 一个无 LLM 依赖的命令行工具，基于 open-mem 记忆库中的已有知识，通过规则和模式识别生成可验证的假设命题，为 OpenCode 提供"可能成立的新观点"清单及推导依据。

---

1. 项目概述

1.1 使命定义

hypothesis-generator 是一个假设挖掘器。它不调用任何外部 AI，只通过 open-mem search 和 open-mem list 获取已有知识，利用可配置的推理规则（如类比迁移、因果倒置、趋势外推、知识空白反推），生成一组结构化的假设命题。所有后续的假设评估、可行性分析、验证规划，完全由 OpenCode 完成。

1.2 核心目标

· 激发新知：从已有知识中推导出尚未被记录的可能性
· 规则驱动：基于逻辑规则而非随机猜测，每条假设附带推导依据
· 可验证性：输出的假设均可被证实或证伪，避免空泛
· 完全本地：只依赖 open-mem，零外部调用

---

2. 技术选型

组件 选型 理由
编程语言 Python 3.10+ 与 open-mem 一致
CLI 框架 typer 轻量、AI 友好
数据源 subprocess.run 调用 open-mem search / open-mem list 获取相关记忆
推理规则 内置规则引擎（可配置 JSON 规则库） 纯逻辑推导，无外部依赖
相似度计算 TF-IDF + 余弦相似度 用于发现可类比迁移的记忆
LLM 调用 无 完全由 OpenCode 内建推理替代

---

3. 核心功能规格

3.1 工作流程

1. 接收用户输入的目标主题（可选），或自动扫描整个记忆库。
2. 调用 open-mem search "<目标主题>" --top-k <N> --json 获取最相关的已有记忆；若未指定主题，则拉取全量记忆并随机选择多个主题。
3. 对检索到的记忆，应用以下内置推理规则生成假设：

规则 逻辑 示例
类比迁移 若 A 领域的方法 X 有效，则类似领域的 B 也可能适用 X "微服务中 Saga 解决分布式事务，那么在 Serverless 架构中是否也可用 Saga？"
因果倒置 若记录的现象是 A→B，则反过来思考 B→A 是否成立 "记录说：数据库拆分导致事务复杂。反过来：事务复杂性是否也限制了拆分粒度？"
趋势外推 若记录表明某趋势在增强，则推测其进一步发展 "容器化比例逐年升高 → 未来非容器化部署可能被淘汰？"
对立补全 若存在 A 的观点，则生成 A 的对立面作为假设 "记录了微服务的优点，假设：微服务在小型项目中可能弊大于利"
空白反推 若 gap-detector 发现空白，则假设填补该空白的关键内容 "容器安全领域空白 → 假设：镜像扫描是容器安全的第一步"
组合创新 将两个看似无关的记忆结合，生成新观点 "知识图谱 + 向量检索 → 假设：混合检索能同时获得精确匹配和语义关联"

4. 每条假设附带：
   · 推导规则名称
   · 依赖的已有记忆 ID 或内容摘要
   · 推导逻辑简述
   · 可验证性提示（如何证实或证伪）
5. 去重：移除表述高度相似的假设。
6. 输出假设清单，按新颖度（与已有记忆的相似度越低越新颖）排序。
7. 不评估假设的正确性或可行性。

3.2 输出内容

每条假设包含：

· 假设命题（一句陈述）
· 推导规则
· 依据记忆
· 可验证性提示

---

4. CLI 接口定义

4.1 命令

```bash
hypothesis-generator [OPTIONS]
```

4.2 参数

参数 类型 说明 默认值
--topic str 目标主题关键词 无（自动扫描全库）
--rules str 启用的规则列表，逗号分隔 all（全部启用）
--max-hypotheses int 最大生成假设数 10
--search-k int 搜索时返回的记忆数 15
--novelty-threshold float 新颖度阈值，假设与已有记忆相似度低于此值才输出 0.7
--output str 输出格式：json 或 markdown json
--open-mem-path str open-mem 可执行文件路径 open-mem
--json flag 强制 JSON 输出 False

4.3 输出格式

JSON 输出:

```json
{
  "topic": "微服务数据库",
  "scan_time": "2026-05-15T20:00:00Z",
  "total_hypotheses": 4,
  "hypotheses": [
    {
      "id": "hyp_001",
      "statement": "Saga 模式可能适用于 Serverless 架构中的分布式事务",
      "rule": "类比迁移",
      "basis": [
        {
          "memory_id": "mem_002",
          "content_preview": "分布式事务的 Saga 模式适合最终一致性场景"
        }
      ],
      "reasoning": "Saga 在微服务中有效，Serverless 函数也具有分布式特征，因此可能适用",
      "verifiability": "搜索 'Serverless Saga' 相关案例或论文，检查是否有实际应用"
    }
  ]
}
```

Markdown 输出:

```markdown
## 💡 假设生成报告

**主题**: 微服务数据库  
**生成假设数**: 4

### 假设列表

| # | 假设 | 规则 | 依据 | 如何验证 |
|:---|:---|:---|:---|:---|
| 1 | Saga 可能适用于 Serverless 架构 | 类比迁移 | mem_002: Saga 适合最终一致性 | 搜索 Serverless Saga 案例 |
| 2 | 小型项目采用微服务弊大于利 | 对立补全 | mem_001: 微服务优点... | 查找小型项目微服务实践报告 |
| 3 | 容器化趋势将导致非容器化部署退出主流 | 趋势外推 | mem_008: 容器化比例逐年升高 | 查看 Gartner/IDC 部署趋势预测 |
| 4 | 镜像扫描是容器安全第一步 | 空白反推 | gap-detector 发现容器安全空白 | 查阅 OWASP 容器安全指南 |

> 💡 **提示**：请对每条假设进行主观评估，选择最值得探索的 1-2 条，规划验证路径（搜索资料、实验、专家访谈等）。验证后可将结论通过 `open-mem add` 存入知识库。
```

---

5. 为 OpenCode 提供的分析指引（Skill 内嵌）

```markdown
---
name: hypothesis-generator
description: 基于已有知识生成可验证的假设命题，不调用外部 LLM
version: 1.0.0
---

# hypothesis-generator

## 命令
- 指定主题: `command("hypothesis-generator --topic '微服务数据库' --output json")`
- 全库扫描: `command("hypothesis-generator --output json")`
- 只看某规则: `command("hypothesis-generator --topic '容器' --rules '类比迁移,趋势外推'")`

## 分析指引（由 OpenCode 执行）

1. **筛选假设**：
   - 阅读全部假设，根据用户兴趣和当前项目优先级，选出最值得探索的 1-2 条。
   - 优先选择新颖度高且可验证的假设。
2. **规划验证**：
   - 针对每条选中的假设，设计验证路径：搜索资料 / 设计实验 / 请教专家 / 构建原型。
   - 告知用户需要做什么、大概需要多久、预期产出什么。
3. **记录结果**：
   - 验证结束后，将结论（证实/证伪/待定）通过 `open-mem add` 存入知识库。
   - 若证实，可进一步调用 `knowledge-synthesis` 合成新知；若证伪，记录为反例记忆，帮助避免未来错误假设。
4. **不调用任何外部 API**，完全使用你自身的推理能力。

## 示例对话
用户："基于我的微服务知识，生一些新想法"
→ 调用 `hypothesis-generator --topic "微服务"`。
→ 回复用户："生成 4 条假设，我认为最有价值的 2 条：
1. **Saga 可能适用于 Serverless 架构**（类比迁移）—— 你的记忆库中有 Saga 的实践，这个假设有探索价值。
2. **小型项目微服务弊大于利**（对立补全）—— 这和你现有认知相反，值得查证。
建议优先验证第 1 条，我可以帮你搜索相关资料。"
```

---

6. 内置推理规则库（默认）

```json
{
  "rules": [
    {
      "name": "类比迁移",
      "enabled": true,
      "logic": "若记忆A中的方法X在领域D1有效，则搜索记忆库中与D1相似但不同的领域D2，生成假设：X可能在D2中有效"
    },
    {
      "name": "因果倒置",
      "enabled": true,
      "logic": "若记忆中存在因果链A→B，生成假设：B→A是否成立"
    },
    {
      "name": "趋势外推",
      "enabled": true,
      "logic": "若多条记忆表明某趋势T在增强，生成假设：T的进一步发展形态"
    },
    {
      "name": "对立补全",
      "enabled": true,
      "logic": "若记忆存在对A的正面描述，生成A的负面假设（反之亦然）"
    },
    {
      "name": "空白反推",
      "enabled": true,
      "logic": "若gap-detector发现某主题空白，生成假设：填补该空白的最可能关键知识点"
    },
    {
      "name": "组合创新",
      "enabled": true,
      "logic": "随机选择两个语义相似度低但各自独立的记忆，生成二者结合的假设"
    }
  ]
}
```

可通过 --rules 选择性启用，或通过自定义 JSON 规则文件（环境变量 HYPOTHESIS_RULES_FILE）覆盖。

---

7. 配置与环境变量

变量名 说明 默认值
OPEN_MEM_PATH open-mem 可执行文件路径 open-mem
HYPOTHESIS_RULES_FILE 自定义推理规则 JSON 文件路径 内建默认规则库

无 LLM 相关配置。

---

8. 测试要求

8.1 单元测试

测试模块 测试内容 覆盖率要求
test_cli.py 参数解析、--rules 过滤、输出格式、错误处理 100%
test_rules.py 每条规则独立运行，验证输出格式合规 100%
test_integration.py 使用真实 open-mem（或 mock）端到端验证 90%

8.2 测试用例

1. 类比迁移规则：预置两条不同领域的记忆，验证能生成迁移假设。
2. 对立补全规则：预置一条优点记忆，验证能生成缺点假设。
3. 规则过滤：--rules '类比迁移' 仅输出该规则生成的假设。
4. 新颖度过滤：--novelty-threshold 0.9 应返回与已有记忆差异大的假设。
5. 空库处理：记忆为空时输出提示。
6. Markdown 输出：含表格和验证提示。
7. open-mem 不可用：错误提示并退出码 1。

---

9. 交付物清单

文件 说明
hypothesis_generator/cli.py CLI 入口，typer 实现
hypothesis_generator/rules.py 推理规则引擎（六条规则）
hypothesis_generator/engine.py 假设生成核心逻辑（检索+规则调用+排序）
pyproject.toml 项目元数据与依赖声明
SKILL.md 内嵌分析指引的 OpenCode Skill 文件
tests/ 单元测试与集成测试
README.md 安装、用法、示例

---

10. 验收标准

· hypothesis-generator --topic "微服务" --output json 返回合法 JSON，含 hypotheses 数组。
· 每条假设包含 statement、rule、basis、reasoning、verifiability。
· --rules 能正确过滤推理规则。
· --novelty-threshold 过滤生效。
· --output markdown 生成含表格和验证提示的报告。
· 无任何网络请求。
· 错误场景有明确提示。
· 在 macOS / Linux / Windows WSL2 上通过全部测试。

---
> **测试覆盖差距（2026-06-12 审核）**
>
> | 优先级 | 缺口 | 说明 |
> |--------|------|------|
> | P1 | open-mem 不可用 → 错误提示并退出码 1 | 未测试（spec 8.2 用例 7） |
> | P2 | `--search-k` CLI 参数 | 未在 CLI 层独立测试 |
> | P2 | 无效 `--rules` 值 | 未测试 |
>