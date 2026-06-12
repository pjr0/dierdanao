---
name: gap-detector
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# gap-detector

核心定位：一个无 LLM 依赖的命令行工具，扫描本地 open-mem 记忆库，通过密度分析和聚类识别知识覆盖的薄弱区域，为 AI Agent 提供"应该补什么"的候选清单。

## 1. 项目概述

### 1.1 使命定义

gap-detector 是一个知识空白扫描器。它不调用任何外部 AI，只通过 open-mem list 拉取全部记忆，对内容进行本地文本聚类和密度分析，找出"记忆数量明显偏少"或"主题之间缺少连接"的区域，并以结构化报告形式输出。所有后续的"为什么这里是空白"、"该优先补什么"的判断，交由 AI Agent 完成。

### 1.2 核心目标

- **发现缺失**：找出知识库中主题覆盖不足的领域
- **数据驱动**：基于密度统计和聚类，不依赖 LLM 猜测
- **可操作报告**：输出结构化的空白清单，含证据和优先级建议
- **完全本地**：只读取本地 open-mem 数据

### 1.3 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 编程语言 | Python 3.10+ | 与 open-mem 一致 |
| CLI 框架 | typer | 轻量、AI 友好 |
| 子进程调用 | subprocess.run | 调用 open-mem list --json 获取全量记忆 |
| 文本聚类 | sklearn.feature_extraction.text.TfidfVectorizer + sklearn.cluster.KMeans | 纯本地、无网络、成熟稳定 |
| LLM 调用 | 无 | 完全由 AI Agent 内建推理替代 |

---

## 2. 核心功能规格

### 2.1 工作流程

1. 调用 `open-mem list --json` 获取所有记忆（含内容与元数据）
2. 将每条记忆的文本进行 TF-IDF 向量化
3. 用 KMeans 将记忆聚类为 K 个主题簇（K 由 `--clusters` 指定或自动计算）
4. 统计每个簇的记忆数量、密度、内聚度
5. 按以下规则识别"空白区域"：
   - **数量空白**：记忆数低于 `--min-cluster-size` 的簇
   - **密度空白**：簇内记忆平均相似度低于 `--min-density` 的簇（说明主题离散，缺乏深入）
   - **孤岛**：与其他任何簇的质心相似度均低于 `--island-threshold` 的单记忆或微型簇
6. 输出空白报告（JSON / Markdown），包含每个空白的证据和 AI Agent 分析指引

### 2.2 空白类型定义

| 空白类型 | 含义 | 报告示例 |
|---------|------|---------|
| 数量稀疏 | 某主题的记忆太少，难以形成体系 | "容器安全"仅有 2 条记忆，远低于均值 |
| 密度不足 | 某主题的记忆分散，缺乏深度探讨 | "分布式事务"内聚度 0.32，记忆之间连接弱 |
| 知识孤岛 | 某条/某簇记忆与其他主题无关联 | "WebAssembly 性能优化"为孤岛，缺乏与前端/后端的连接 |
| 缺失连接 | 两个相关但缺乏直接连接的簇 | "微服务架构"与"容器化部署"之间缺少直接关联记忆 |

---

## 3. CLI 接口定义

### 3.1 命令

```bash
gap-detector [OPTIONS]
```

### 3.2 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--clusters` | int | 聚类簇数（K），设为 0 则自动选择 | 0 (自动) |
| `--min-cluster-size` | int | 最少记忆数阈值，低于此值标记为空白 | 3 |
| `--min-density` | float | 最低内聚度阈值 | 0.35 |
| `--island-threshold` | float | 孤岛判断的相似度上限 | 0.3 |
| `--output` | str | 输出格式：json 或 markdown | json |
| `--open-mem-path` | str | open-mem 可执行文件路径 | open-mem |
| `--top-keywords` | int | 每个簇展示的关键词数量 | 5 |
| `--json` | flag | 强制 JSON 输出 | False |

### 3.3 输出格式

#### JSON 输出

```json
{
  "scan_time": "2026-05-15T14:00:00Z",
  "total_memories": 47,
  "num_clusters": 5,
  "gaps": [
    {
      "type": "数量稀疏",
      "cluster_id": 3,
      "cluster_keywords": ["容器", "安全", "镜像", "漏洞", "扫描"],
      "memory_count": 2,
      "avg_cluster_size": 9.4,
      "evidence": "该主题仅有 2 条记忆，远低于平均值 9.4，知识覆盖严重不足"
    },
    {
      "type": "知识孤岛",
      "cluster_id": -1,
      "memory_id": "mem_abc123",
      "content_preview": "WebAssembly 可以实现接近原生的浏览器性能",
      "evidence": "该记忆与所有主题簇的相似度均低于 0.3，缺乏上下文连接"
    }
  ],
  "cluster_summary": [
    {
      "cluster_id": 0,
      "keywords": ["微服务", "架构", "拆分", "数据库", "通信"],
      "size": 12,
      "density": 0.52
    }
  ]
}
```

#### Markdown 输出

```markdown
## 知识空白扫描报告

**扫描时间**: 2026-05-15T14:00:00Z
**总记忆数**: 47 | **主题簇数**: 5

### 发现的空白

| 类型 | 主题关键词 | 证据 |
|:---|:---|:---|
| 数量稀疏 | 容器、安全、镜像 | 仅 2 条记忆（均值 9.4），覆盖严重不足 |
| 知识孤岛 | WebAssembly 性能优化 | 与其他所有主题相似度 < 0.3 |

### 主题分布

| 簇 | 关键词 | 记忆数 | 内聚度 |
|:---|:---|:---|:---|
| 0 | 微服务, 架构, 拆分 | 12 | 0.52 |
| 1 | 分布式, 事务, Saga | 9 | 0.48 |
| 2 | Kubernetes, 编排, 容器 | 8 | 0.45 |
| 3 | **容器, 安全, 镜像** [稀疏] | **2** | 0.61 |
| 4 | CI/CD, 流水线, 部署 | 10 | 0.50 |

> **提示**：请自行分析每个空白的填补优先级、推荐学习资源方向，并决定是否需要主动搜集相关领域知识。
```

---

## 4. 配置与环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPEN_MEM_PATH` | open-mem 可执行文件路径 | open-mem |

仅此一个环境变量，无 LLM 相关配置。

---

## 5. AI Agent 分析指引

### 5.1 Skill 命令映射

- 全库扫描: `command("gap-detector --output json")`
- 快速查看: `command("gap-detector --output markdown --clusters 5")`

### 5.2 分析步骤

1. **解读扫描报告**：关注 `gaps` 数组中每个空白的 `type` 和 `evidence`。`数量稀疏` 意味着该主题需要更多输入；`知识孤岛` 意味着需要为它建立与其他主题的连接；`密度不足` 意味着该主题的记忆虽然多但离散，需要深度整合
2. **排序优先级**：高频主题关联的空白优先（如"容器安全"直接关联主簇"Kubernetes"）；知识孤岛中，与当前活跃项目相关的优先处理
3. **生成行动建议**：针对每个高优先级空白，给出 1-2 个具体的补全建议（如搜索方向、推荐资料、可以问自己的问题）；若发现两个相关但无连接的主题簇，建议创建一条"桥接记忆"连接二者
4. **不调用任何外部 API**，完全使用你自身的推理能力

### 5.3 示例对话

用户："扫描我的知识库空白"

- 调用 `gap-detector`
- 回复用户："发现 2 个主要空白：
  1. **容器安全**只有 2 条记忆，远低于均值。建议主动搜索容器镜像扫描、K8s 安全策略相关内容。
  2. **WebAssembly 性能优化**是知识孤岛，与你的前端和后端主题都没有关联。建议补充它在前端框架或后端运行时中的应用场景。
  优先建议先补容器安全，因为它直接关联你最大的主题簇 Kubernetes。"

---

## 6. 需求清单

- **GAP-001**: 正常扫描 — 预置 30+ 条记忆，正确返回空白报告
- **GAP-002**: 空库处理 — 无记忆时返回明确提示而非崩溃
- **GAP-003**: 单记忆库 — 只有 1 条记忆时，全部标记为孤岛
- **GAP-004**: 均匀分布 — 所有簇大小相近时，报告无严重空白
- **GAP-005**: Markdown 输出 — 含表格和提示语
- **GAP-006**: open-mem 不可用 — 错误提示并退出码 1
- **GAP-007**: 自动 K 值 — `--clusters 0` 时自动选择合理簇数
- **GAP-008**: 密度计算 — 内聚度数值在 0-1 范围内，空簇可正确处理

---

## 7. 测试映射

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

---

## 8. 测试要求

### 8.1 单元测试

| 测试模块 | 测试内容 | 覆盖率要求 |
|---------|---------|-----------|
| `test_cli.py` | 参数解析、--clusters 设置、JSON/Markdown 输出 | 100% |
| `test_clustering.py` | TF-IDF 向量化、KMeans 聚类正确性、密度计算 | 95% |
| `test_gap_detection.py` | 数量空白、孤岛检测、缺失连接识别 | 95% |
| `test_integration.py` | 调用真实 open-mem list（或 mock）端到端验证 | 90% |

### 8.2 测试用例

1. **正常扫描**：预置 30+ 条记忆，验证能正确返回空白报告
2. **空库处理**：无记忆时返回明确提示而非崩溃
3. **单记忆库**：只有 1 条记忆时，全部标记为孤岛
4. **均匀分布**：所有簇大小相近时，报告应无严重空白
5. **Markdown 输出**：验证含表格和提示语
6. **open-mem 不可用**：给出错误提示并退出码 1
7. **自动 K 值选择**：`--clusters 0` 时自动选择合理的簇数
8. **密度计算正确性**：验证内聚度数值在 0-1 范围内且逻辑正确

---

## 9. 交付物清单

| 文件 | 项目路径 | 说明 |
|------|---------|------|
| `gap_detector/cli.py` | `src/dierdanao/gap_detector/cli.py` | CLI 入口，typer 实现 |
| `gap_detector/clustering.py` | `src/dierdanao/gap_detector/clustering.py` | TF-IDF + KMeans 聚类逻辑 |
| `gap_detector/gap_finder.py` | `src/dierdanao/gap_detector/gap_finder.py` | 空白检测规则（稀疏、孤岛、低密度） |
| `SKILL.md` | `src/dierdanao/skills/gap-detector/SKILL.md` | AI Agent Skill 文件 |
| `tests/` | `tests/test_gap_detector/` | 单元测试与集成测试 |

---

## 10. 验收标准

- `gap-detector --output json` 返回合法 JSON，包含 gaps 和 cluster_summary
- 每条 gap 包含 type、evidence，无 LLM 生成的分析结论
- 数量稀疏正确标记记忆数低于 `--min-cluster-size` 的簇
- 知识孤岛正确标记孤立记忆
- `--output markdown` 生成可读表格，无分析结论
- 无任何网络请求发生
- open-mem 未安装或无记忆时，输出人类可读的错误信息
