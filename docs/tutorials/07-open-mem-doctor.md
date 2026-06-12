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
  "overall_status": "healthy",
  "checks": [
    {"id": "S01", "name": "CLI 可用性", "status": "pass"},
    {"id": "S02", "name": "模块导入", "status": "pass"},
    {"id": "H01", "name": "Embedding 服务连通", "status": "pass"},
    {"id": "H02", "name": "FAISS 索引完整性", "status": "pass"},
    {"id": "H03", "name": "SQLite 数据库可读写", "status": "pass"}
  ]
}
```

### 只运行特定检查

```bash
# 只检查健康相关的检查项
open-mem-doctor --checks health --output markdown

# 只检查结构相关的检查项
open-mem-doctor --checks structure --output json
```

### 检查项说明

| 类别 | 编号 | 检查内容 |
|------|------|----------|
| 结构 (structure) | S01-S05 | CLI 可用、模块导入、版本一致性、包完整性 |
| 健康 (health) | H01-H09 | Embedding 连通、FAISS 索引、SQLite、数据目录权限、数据完整性 |

## AI Agent 对话示例

```
用户："安装完了，帮我验证一下有没有问题"
AI → open-mem-doctor --output json
→ "14 项检查全部通过，overall_status: healthy。系统运行正常。"
```
