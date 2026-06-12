# 用例 3：发现知识空白

> 让 AI 帮你找出知识库的薄弱环节，知道该补什么。

## 场景

你在某个领域积累了上百条知识，但不确定哪些方面还不够深入。gap-detector 通过聚类分析告诉你哪里是盲区。

## 步骤

```bash
# 全库扫描空白
gap-detector --output markdown
```

输出示例：

```
## 🕳️ 知识空白扫描报告

| 类型 | 主题关键词 | 证据 |
|:---|:---|:---|
| 数量稀疏 | 容器、安全、镜像 | 仅 2 条记忆（均值 9.4） |
| 知识孤岛 | WebAssembly | 与其他主题无关联 |
```

### 参数调优

```bash
# 手动指定聚类数量
gap-detector --clusters 5 --output json

# 调整空白灵敏度
gap-detector --min-cluster-size 5 --min-density 0.4 --output json
```

## AI Agent 对话示例

```
用户："我的知识库在哪些方面还有盲区？"
AI → gap-detector --output markdown
→ "发现 2 个主要空白：容器安全只有 2 条记忆，建议补充容器镜像扫描相关内容..."
```
