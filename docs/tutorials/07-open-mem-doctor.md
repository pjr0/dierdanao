# 用例 7：健康诊断

> 14 项检查，一键了解 dierdanao 的安装和运行状态。

## 场景

安装了 dierdanao，但不确定一切是否正常——Embedding 服务通不通？数据目录有没有权限问题？FAISS 索引是否完整？open-mem-doctor 帮你逐项排查。

## 步骤

```bash
# 全部 14 项检查
open-mem-doctor --output json
```

输出示例：

```json
{
  "overall_status": "HEALTHY",
  "summary": {
    "total": 14,
    "passed": 14,
    "warned": 0,
    "failed": 0
  },
  "checks": [
    {"id": "C01", "name": "open-mem CLI availability", "status": "PASS"},
    {"id": "C02", "name": "Data directory readability", "status": "PASS"},
    {"id": "C03", "name": "FAISS index integrity", "status": "PASS"},
    {"id": "C04", "name": "SQLite database integrity", "status": "PASS"},
    {"id": "C08", "name": "Embedding service connectivity", "status": "PASS"},
    {"id": "S01", "name": "Skill: Contradiction Finder", "status": "PASS"},
    {"id": "S02", "name": "Skill: Gap Detector", "status": "PASS"}
  ]
}
```

### 只运行特定检查

```bash
# 只运行指定 ID 的检查
open-mem-doctor --checks C01,C02,C08 --output markdown

# 只检查技能
open-mem-doctor --checks S01,S02,S03,S04,S05 --output json
```

### 检查项说明

| 类别 | 编号 | 检查内容 |
|------|------|----------|
| 核心 (core) | C01-C02 | CLI 可用性、数据目录可读性 |
| 引擎 (engine) | C03-C05 | FAISS 索引完整性、SQLite 完整性、FAISS-SQLite 一致性 |
| 健康 (health) | C06-C09 | 记忆数量、磁盘空间、Embedding 连通、最近操作 |
| 技能 (skills) | S01-S05 | contradiction-finder、gap-detector、hypothesis-generator、knowledge-linker、knowledge-synthesis |

## AI Agent 对话示例

```
用户："安装完了，帮我验证一下有没有问题"
AI → open-mem-doctor --output json
→ "14 项检查全部通过，overall_status: HEALTHY。系统运行正常。"
```
