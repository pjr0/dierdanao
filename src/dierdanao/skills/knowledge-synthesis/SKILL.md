---
name: knowledge-synthesis
description: 聚合某主题下的记忆，触发知识合成，不调用外部 LLM
version: 1.1.0
---

# knowledge-synthesis

## 项目级记忆
如果项目根目录存在 `.open-mem/`（已初始化的项目级记忆库），
knowledge-synthesis 调用 `open-mem` 子进程时会自动发现并使用它。

```bash
# 在项目根目录下直接使用
knowledge-synthesis --topic "微服务数据库" --output json
```

## 命令
- 指定主题合成: `command("knowledge-synthesis --topic '微服务数据库' --output json")`
- 自动选择最成熟主题: `command("knowledge-synthesis --output json")`
- 快速查看: `command("knowledge-synthesis --topic '微服务' --output markdown")`

## 分析指引（由 OpenCode 执行）

1. **检查状态**：
   - 若返回 `status: "insufficient"`，告知用户该主题记忆不足，建议继续积累。
   - 若返回 `status: "ready"`，继续下一步。
2. **处理重复记忆**：
   - 查看 `duplicates` 数组，对高度重复的记忆对，建议用户删除或合并。
   - 可调用 `open-mem update` 将重复记忆合并为一条。
3. **逐条阅读候选记忆**：
   - 提取每条记忆的核心观点（一句话概括）。
   - 识别观点间的层次：哪些是**原则/理论**，哪些是**模式/方法**，哪些是**实践/案例**。
4. **生成合成总结**：
   - 按"总-分"结构组织：先给出该主题的 1-2 句总体描述。
   - 然后按层次展开（原则 → 方法 → 案例）。
   - 标注每条观点的来源记忆 ID，保留可追溯性。
5. **存入知识库**：
   - 将合成结果用 `open-mem add "合成内容" --meta '{"type":"synthesis","topic":"...","sources":["mem_001",...]}'` 存入。
   - 可选：调用 `open-mem compress --topic "..."` 清理原始散落记忆。
6. **不调用任何外部 API**，完全使用你自身的推理能力。

## 示例对话
用户："帮我合成微服务数据库方面的知识"
→ 调用 `knowledge-synthesis --topic "微服务数据库"`。
→ 若 ready，逐条分析记忆，输出：
"## 微服务数据库 — 知识合成
**核心原则**: 微服务架构倡导每个服务拥有独立数据库，以实现松耦合和独立部署。
**常见模式**: Saga 用于处理分布式事务，CQRS 用于跨服务查询。
**实践经验**: 我们正在从单体迁移，数据库拆分面临事务一致性挑战。
**来源**: mem_001, mem_002, mem_003
已将合成结果存入知识库。"
