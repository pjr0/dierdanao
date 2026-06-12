# 用例 7：健康诊断

> 让 AI 给 dierdanao 做一次全身检查。

## 场景

你刚装完 dierdanao，或者某天 open-mem 搜索没反应了——你想知道系统到底哪里出了问题。

## 对话

**你**：诊断我的记忆引擎

**AI**：**14 项检查全部通过，整体状态：HEALTHY。**

| 检查项 | 状态 |
|--------|------|
| C01 open-mem CLI 可用 | PASS |
| C02 数据目录可读 | PASS |
| C03 FAISS 索引完整 | PASS |
| C08 Embedding 服务连通 | PASS |
| S01-S05 所有技能 | PASS |

运行正常。
```
> open-mem-doctor --output json
```

---

**你**：只检查 C01 和 C03 两项

**AI**：C01 PASS，C03 PASS。
```
> open-mem-doctor --checks C01,C03 --output json
```

## AI 在背后做了什么

| 你说 | AI 执行 |
|------|---------|
| "诊断我的记忆引擎" | `open-mem-doctor --output json` |
| "只检查 C01,C03" | `open-mem-doctor --checks C01,C03 --output json` |
