---
name: hypothesis-generator
description: 基于已有知识生成可验证的假设命题，不调用外部 LLM
version: 1.1.0
---

# hypothesis-generator

## 项目级记忆
如果项目根目录存在 `.open-mem/`（已初始化的项目级记忆库），
hypothesis-generator 调用 `open-mem` 子进程时会自动发现并使用它。

```bash
# 在项目根目录下直接使用
hypothesis-generator --topic "微服务" --output json
```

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
