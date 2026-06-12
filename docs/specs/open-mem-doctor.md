---
name: open-mem-doctor
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# open-mem-doctor

## 1. 项目概述

### 1.1 使命定义

open-mem 的"体检医生"。不调用任何外部 AI，只通过本地检测手段评估 open-mem 是否处于健康运行状态。当 AI Agent 或用户怀疑记忆系统出现故障时，调用 doctor 获取一份全面的健康诊断报告。

### 1.2 核心目标

- **一键体检**：单条命令完成全部 14 项健康检查
- **分级报告**：PASS / WARN / FAIL 分级，严重问题突出显示
- **可操作建议**：FAIL 项给出具体修复指引
- **零副作用**：只读检查，不修改任何数据

---

## 2. CLI 接口定义

```bash
open-mem-doctor [OPTIONS]
```

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--output` | str | json / markdown | json |
| `--open-mem-path` | str | open-mem 路径 | open-mem |
| `--data-dir` | str | 数据目录（自动检测） | 自动 |
| `--checks` | str | 逗号分隔检查项列表（如 "C01,C02"） | 全部 |
| `--verbose` | flag | 显示详细诊断信息 | False |

### 2.1 检查项一览

| 编号 | 检查项 | 说明 |
|------|--------|------|
| C01 | open-mem CLI 可用性 | 执行 `open-mem --help` 验证 |
| C02 | 数据目录可读性 | 目录存在且可读 |
| C03 | FAISS 索引完整性 | `faiss.read_index()` 可加载 |
| C04 | SQLite 数据库完整性 | `PRAGMA integrity_check` 通过 |
| C05 | FAISS vs SQLite 一致性 | 两者计数匹配 |
| C06 | 记忆数量健康 | 统计总记忆数和压缩数 |
| C07 | 磁盘空间 | 可用空间 >= 100MB |
| C08 | Embedding 服务连通性 | API 返回 200 |
| C09 | 最近操作时间 | 7 天内有操作记录 |
| S01-S05 | 卫星工具健康 | contradiction-finder 等 5 个工具 |

---

## 3. 需求清单

- **DOCTOR-001**: 全部 PASS — 所有检查通过时 `overall_status` 为 HEALTHY
- **DOCTOR-002**: 部分 FAIL — 模拟 FAISS 损坏，C03 返回 FAIL，总体为 CRITICAL
- **DOCTOR-003**: 部分 WARN — 模拟磁盘空间不足，C07 返回 WARN，总体为 DEGRADED
- **DOCTOR-004**: 全部 Skill 在线 — S01-S05 全部 PASS
- **DOCTOR-005**: Skill 未安装 — 对应 S 项返回 FAIL
- **DOCTOR-006**: open-mem CLI 不可用 — C01 返回 FAIL 并给出提示
- **DOCTOR-007**: 空库 — 无记忆时 C06 返回正常报告（INFO/PASS）
- **DOCTOR-008**: `--checks` 过滤 — 只输出指定检查项
- **DOCTOR-009**: JSON 输出 — 含 checks、overall_status、summary 字段
- **DOCTOR-010**: Markdown 输出 — 含表格和提示语
- **DOCTOR-011**: Skill 版本不匹配 — S 项返回 WARN（待补充测试）

---

## 4. 测试映射

| 编号 | 测试函数 |
|------|---------|
| DOCTOR-001 | `test_compute_overall_status_healthy`, `test_output_json_all_pass` |
| DOCTOR-002 | `test_compute_overall_status_critical` |
| DOCTOR-003 | `test_compute_overall_status_degraded`, `test_check_disk_space_with_dir` |
| DOCTOR-004 | `test_check_skill_real_installed` |
| DOCTOR-005 | `test_check_skill_not_installed` |
| DOCTOR-006 | `test_check_cli_available_not_found`, `test_check_cli_available_failed_run` |
| DOCTOR-007 | `test_check_memory_count_health_empty_db`, `test_check_memory_count_health_no_db` |
| DOCTOR-008 | `test_cli_checks_filter`, `test_run_all_checks_filtered` |
| DOCTOR-009 | `test_cli_json_flag`, `test_output_json_all_pass`, `test_output_json_with_fix` |
| DOCTOR-010 | `test_output_markdown_contains_table`, `test_output_markdown_healthy_no_recommendations` |
| DOCTOR-011 | *待补充* |
