---
name: contradiction-finder
description: 扫描本地记忆库，识别潜在的知识矛盾，不调用外部 LLM
version: 1.2.0
---

# contradiction-finder

## 前置条件

- `open-mem` CLI 已安装且环境变量已配置
- 项目根目录存在 `.open-mem/`（已初始化）则自动使用项目级记忆库，否则回退到 `~/.open-mem/data/`（全局模式）

## 命令

- 全库扫描: `command("contradiction-finder --output json")`
- 快速查看: `command("contradiction-finder --output markdown --similarity-threshold 0.8")`
- 高阈值精确筛选: `command("contradiction-finder --similarity-threshold 0.9 --output json")`
- 限制返回数量: `command("contradiction-finder --max-pairs 10 --output json")`

## 分析指引（由 AI Agent 执行）

1. **解读矛盾报告**：
   - 每条矛盾对包含 `memory_a`、`memory_b`、相似度、证据列表
   - 相似度越高，且证据具体（如明确的对立关键词），越可能是真实矛盾
2. **判定矛盾真伪**：
   - 阅读记忆 A 和 B 的完整内容（通过 `open-mem search` 获取），判断它们是否在同一语境下冲突
   - 例："共享数据库很方便"可能是单体场景，而"微服务应避免共享数据库"是微服务场景，两者不构成真正矛盾
3. **处理建议**：
   - 确认为矛盾：询问用户希望采纳哪一方，或记录为"争议待解决"
   - 伪矛盾：建议为两条记忆添加上下文备注，避免未来再次误报
4. **不调用任何外部 API**，完全使用你自身的推理能力

## 示例对话

用户："检查我的知识库有没有自相矛盾的地方"

→ 调用 `contradiction-finder --output json`

→ 回复："发现 2 处潜在矛盾：
1. '单体应用共享数据库很方便' vs '微服务架构应该避免共享数据库' (相似度 0.83) — 不同架构场景下的合理差异，并非真正矛盾。建议为两条笔记分别标注【单体】和【微服务】语境。
2. 'Saga 保证最终一致性' vs '最终一致性可能引发异常' (相似度 0.79) — 一个强调优点，一个指出风险，构成观点互补。建议合并为一条全面的分析笔记。"
