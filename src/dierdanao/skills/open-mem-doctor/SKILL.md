---
name: open-mem-doctor
description: 全面检测 open-mem 记忆引擎的运行健康状况，不调用外部 LLM
version: 1.1.0
---

# open-mem-doctor

## 前置条件

- `open-mem` CLI 已安装且环境变量已配置
- 项目根目录存在 `.open-mem/`（已初始化）则自动使用项目级记忆库，否则回退到 `~/.open-mem/data/`（全局模式）

## 命令

- 全面体检: `command("open-mem-doctor --output json")`
- 快速查看: `command("open-mem-doctor --output markdown")`
- 只检查某几项: `command("open-mem-doctor --checks 'C01,C03,C04' --output json")`

## 健康检查项说明

### open-mem 引擎 (C01-C09)

| 编号 | 检查项 | 说明 |
|:---|:---|:---|
| C01 | open-mem CLI 可用性 | 确认 open-mem 命令可执行 |
| C02 | 数据目录可读性 | 确认数据目录存在且可读 |
| C03 | FAISS 索引完整性 | FAISS 索引文件可正常加载 |
| C04 | SQLite 数据库完整性 | 执行 PRAGMA integrity_check |
| C05 | FAISS vs SQLite 一致性 | 对比两者记忆计数是否匹配 |
| C06 | 记忆数量健康 | 统计总记忆数和压缩数 |
| C07 | 磁盘空间 | 检查数据目录所在分区可用空间 |
| C08 | Embedding 服务连通性 | 向 embedding 服务发送轻量请求 |
| C09 | 最近操作时间 | 查询最近记忆操作时间 |

### 卫星 Skill (S01-S05)

| 编号 | 检查项 | 说明 |
|:---|:---|:---|
| S01 | contradiction-finder | CLI 可用 + 模块可导入 |
| S02 | gap-detector | 同上 |
| S03 | hypothesis-generator | 同上 |
| S04 | knowledge-linker | 同上 |
| S05 | knowledge-synthesis | 同上 |

## 分析指引（由 AI Agent 执行）

1. **解读诊断报告**：
   - `overall_status` = `HEALTHY`：一切正常
   - `overall_status` = `DEGRADED`：存在 WARN 项，建议关注但可继续使用
   - `overall_status` = `CRITICAL`：存在 FAIL 项，需立即处理
   - 对每个 FAIL 项查看 `fix` 字段获取修复建议
2. **建议行动**：
   - CRITICAL：建议用户立即修复，可提供具体命令指引
   - WARN：作为预防性建议向用户提出
3. **不调用任何外部 API**，完全使用你自身的推理能力

## 示例对话

用户："我的 open-mem 好像出问题了，搜索老是没结果"

→ 调用 `open-mem-doctor --output json`

→ 回复："诊断发现 1 个问题和 1 个警告：
1. FAIL **FAISS 索引损坏（C03）**：索引文件无法加载。尝试从备份恢复或重新 init。
2. WARN **磁盘空间不足（C07）**：仅剩 45MB，低于建议值 100MB。
整体状态 CRITICAL，建议先处理索引损坏问题。"
