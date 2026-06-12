# 用例 2：知识矛盾检测

> 让 AI 帮你发现知识库中的自相矛盾之处，避免认知冲突。

## 场景

你的知识库越来越大，不同时间记录的观点可能相互矛盾。比如，你既记录了"单体数据库很方便"，又记录了"微服务应避免共享数据库"，这两条其实藏着架构决策的矛盾。

## 步骤

```bash
# 全库扫描，找出潜在矛盾
contradiction-finder --output markdown
```

输出示例：

```
## ⚠️ 潜在矛盾报告

| # | 记忆 A | 记忆 B | 相似度 | 证据 |
|:---|:---|:---|:---|:---|
| 1 | 单体应用共享数据库... | 微服务架构应该避免... | 0.83 | 对立关键词 |
```

### 参数调优

```bash
# 提高相似度阈值，只检测高度相似的矛盾对
contradiction-finder --similarity-threshold 0.85 --output json

# 使用自定义对立词库
contradiction-finder --dictionary /path/to/my_dict.json --output json

# 限制返回数量
contradiction-finder --max-pairs 5 --output json
```

## AI Agent 对话示例

```
用户："检查我的知识库有没有自相矛盾的地方"
AI → contradiction-finder --output json
→ "发现 2 处潜在矛盾，其中 1 处是高置信度的真正矛盾..."
```
