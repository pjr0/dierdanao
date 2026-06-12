# 用例 1：构建你的个人知识库

> 让 AI 帮你记住一切重要信息，随时可以检索。

## 场景

你正在学习一个新领域，不断遇到新概念、新想法，但过几天就忘了。你希望有个"外脑"来存储和检索这些知识。

## 步骤

### 1. 添加记忆

让 AI Agent 帮你记下每次学到的新知识：

```bash
open-mem add "事件驱动架构通过异步消息实现服务间通信，降低耦合度" --json
open-mem add "Saga 模式是处理分布式事务的一种方案，通过补偿事务保证最终一致性" --json
open-mem add "CQRS 模式将命令和查询分离，优化读写性能" --json
```

### 2. 检索记忆

当需要回忆时，语义搜索会自动找到相关内容，不需要精确匹配关键词：

```bash
open-mem search "分布式事务怎么处理" --top-k 3 --json
```

即使你只记得"分布式"和"事务"这样的片段，也能找到 `Saga 模式` 那条记忆。

### 3. 查看所有记忆

```bash
open-mem list --recent 20 --json
```

### 4. 更新或删除

```bash
# 更新
open-mem update --id mem_xxx --content "更正后的内容" --json

# 删除
open-mem delete --id mem_xxx --json
```

## AI Agent 对话示例

```
用户："记住，事件驱动架构的核心是异步消息传递"
AI → open-mem add "事件驱动架构通过异步消息实现服务间通信" --json

用户："我之前记过关于事件驱动的内容吗？"
AI → open-mem search "事件驱动" --top-k 3 --json
→ "有的，你之前记录过：'事件驱动架构通过异步消息实现服务间通信'"
```
