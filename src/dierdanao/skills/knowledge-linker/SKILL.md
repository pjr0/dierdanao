---
name: knowledge-linker
description: 查询本地记忆库中与新知识语义相近的已有记忆，不调用外部 LLM
version: 2.2.0
---

# knowledge-linker

## 前置条件

- `open-mem` CLI 已安装且环境变量已配置
- 项目根目录存在 `.open-mem/`（已初始化）则自动使用项目级记忆库，否则回退到 `~/.open-mem/data/`（全局模式）

## 命令

- 查询: `command("knowledge-linker '<新知识>' --output json")`
- 简洁查看: `command("knowledge-linker '<新知识>' --output markdown --top-k 3")`
- 调整阈值: `command("knowledge-linker '<新知识>' --threshold 0.8 --output json")`
- 带元数据: `command("knowledge-linker '<新知识>' --include-metadata --output json")`

## 分析指引（由 AI Agent 执行）

1. **接收查询结果**：解析返回的 JSON，提取 `matches` 数组
2. **评估相似度**：优先关注 `strength == "strong"` 的记忆（`--fuzzy-threshold` 默认 0.80 以上），`weak`（0.65-0.80）作为弱相关参考
3. **自行判断关系**：阅读每条匹配记忆的内容，与新知识对比，推断关系类型：
   - **相似** — 表达相近的观点或事实
   - **补充** — 新知识扩展或细化了已有知识
   - **矛盾** — 观点或事实存在冲突
   - **因果** — 已有知识是背景或原因，新知识是结果或发展
   - **实践应用** — 已有知识是理论，新知识是实践案例
4. **生成建议链接**：若匹配记忆的元数据中包含 `title`，使用 `[[title]]` 格式；若无标题，截取内容前 50 字符作为链接文本；向用户展示关系后询问是否写入笔记
5. **不调用任何外部 API 进行分析**，完全使用你自身的推理能力

## 示例对话

用户："帮我分析这条知识和什么相关：我们正在从单体架构迁移到微服务"

→ 调用 `knowledge-linker "我们正在从单体架构迁移到微服务" --output json`

→ 回复："发现 2 条高度相关记忆：
1. [[微服务数据库设计]] (相似度 0.87) — 这是理论说明，你们现在做的正是它的实践，关系是**实践应用**。
2. [[分布式事务 Saga]] (相似度 0.73) — 拆分数据库后的事务挑战与此直接相关，关系是**因果**。
建议在笔记中添加这两个双向链接。"
