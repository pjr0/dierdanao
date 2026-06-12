# 用例 4：从知识中生成新假设

> 让 AI 基于已有知识推导新想法，激发创新。

## 场景

你有一定量的知识积累，但想要一些新的灵感——把不同领域的知识交叉组合，生成可验证的新假设。

## 步骤

```bash
# 全库扫描生成假设
hypothesis-generator --output markdown
```

### 指定主题

```bash
# 聚焦某个主题
hypothesis-generator --topic "微服务" --output json
```

### 选择特定推理规则

```bash
# 只启用类比迁移和趋势外推
hypothesis-generator --topic "容器" --rules "类比迁移,趋势外推" --output markdown
```

输出示例：

```
## 💡 假设生成报告

| # | 假设 | 规则 | 如何验证 |
|:---|:---|:---|:---|
| 1 | Saga 可能适用于 Serverless | 类比迁移 | 搜索 Serverless Saga 案例 |
| 2 | 容器化趋势加速 | 趋势外推 | 查看 Gartner 预测 |
```

## AI Agent 对话示例

```
用户："基于我的微服务知识，生一些新想法"
AI → hypothesis-generator --topic "微服务" --output json
→ "生成 4 条假设，最有价值的一条：Saga 可能适用于 Serverless 架构..."
```
