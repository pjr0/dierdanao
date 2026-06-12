---
name: gap-detector
description: 扫描本地记忆库，识别知识覆盖空白，不调用外部 LLM
version: 1.2.0
---

# gap-detector

## 前置条件

- `open-mem` CLI 已安装且环境变量已配置
- 项目根目录存在 `.open-mem/`（已初始化）则自动使用项目级记忆库，否则回退到 `~/.open-mem/data/`（全局模式）

## 命令

- 全库扫描: `command("gap-detector --output json")`
- 指定簇数: `command("gap-detector --output markdown --clusters 5")`
- 调整空白阈值: `command("gap-detector --min-cluster-size 5 --min-density 0.3 --output json")`

## 分析指引（由 AI Agent 执行）

1. **解读扫描报告**：
   - 关注 `gaps` 数组中每个空白的 `type` 和 `evidence`
   - `数量稀疏` 意味着该主题需要更多输入
   - `知识孤岛` 意味着需要建立与其他主题的连接
   - `密度不足` 意味着该主题的记忆虽然多但离散，需要深度整合
2. **排序优先级**：
   - 高频主题关联的空白优先（如"容器安全"直接关联主簇"Kubernetes"）
   - 知识孤岛中，与当前活跃项目相关的优先处理
3. **生成行动建议**：
   - 针对每个高优先级空白，给出 1-2 个具体的补全建议（搜索方向/推荐资料/可问自己的问题）
   - 若发现两个相关但无连接的主题簇，建议创建一条"桥接记忆"连接二者
4. **不调用任何外部 API**，完全使用你自身的推理能力

## 示例对话

用户："扫描我的知识库空白"

→ 调用 `gap-detector --output json`

→ 回复："发现 2 个主要空白：
1. **容器安全**只有 2 条记忆，远低于均值。建议主动搜索容器镜像扫描、K8s 安全策略相关内容。
2. **WebAssembly 性能优化**是知识孤岛，与你的前端和后端主题都没有关联。建议补充它在前端框架或后端运行时中的应用场景。
优先建议先补容器安全，因为它直接关联你最大的主题簇 Kubernetes。"
