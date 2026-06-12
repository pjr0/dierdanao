# 用例 2：知识矛盾检测

> 让 AI 帮你发现知识库中的自相矛盾之处，避免认知冲突。

## 场景

你在研究社会科学，不同来源记录的观点可能存在深层矛盾。比如你同时记录了"个体能够在道德困境中做出正确判断"，又在另一些研究中看到"群体中的个体会服从权威做出违背良心的行为"——这两条并非记录错误，而是指向了一个值得深挖的学术矛盾。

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
| 1 | 个体具有独立道德判断力... | 群体中个体倾向于服从权威... | 0.83 | 对立关键词 |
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
→ "发现 2 处潜在矛盾，其中 1 处是高置信度的深层矛盾：
   '个体道德判断力' vs '群体服从权威倾向'。
   这不是简单的记录错误——这是社会心理学的一个核心张力。"
```
