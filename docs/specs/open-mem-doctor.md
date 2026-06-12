---
name: open-mem-doctor
version: 1.0.0
status: stable
last_updated: 2026-06-13
---

# open-mem-doctor

核心定位：一个无 LLM 依赖的命令行工具，全面检测 open-mem 记忆引擎的运行健康状况，包括 CLI 可用性、数据完整性、存储状态和 Embedding 服务连通性。

## 1. 项目概述

### 1.1 使命定义

open-mem-doctor 是 open-mem 的"体检医生"。它不调用任何外部 AI，只通过本地检测手段评估 open-mem 是否处于健康运行状态。当 AI Agent 或用户怀疑记忆系统出现故障时（搜索无结果、添加记忆失败、响应异常慢），调用 doctor 获取一份全面的健康诊断报告，快速定位问题根因。

### 1.2 核心目标

- **一键体检**：单条命令完成所有健康检查，无需逐一手动排查
- **分级报告**：每条检查项输出 PASS / WARN / FAIL 状态，严重问题突出显示
- **可操作建议**：针对 FAIL 项给出具体的修复指引
- **完全本地**：只读取本地文件系统和调用本地 open-mem CLI，无网络依赖
- **零副作用**：只读检查，不修改任何数据

### 1.3 技术选型

| 组件 | 选型 | 理由 |
|------|------|------|
| 编程语言 | Python 3.10+ | 与 open-mem 一致 |
| CLI 框架 | typer | 轻量、AI 友好 |
| 子进程调用 | subprocess.run | 调用 open-mem 命令获取引擎状态 |
| 文件操作 | pathlib / os | 检查 FAISS 索引、SQLite DB、磁盘空间 |
| 数据库查询 | sqlite3（内置） | 直接打开 metadata.db 执行只读 SQL |
| FAISS 读取 | faiss.read_index | 验证索引文件可加载、检查向量维度一致性 |
| LLM 调用 | 无 | 完全由 AI Agent 内建推理替代 |

---

## 2. 核心功能规格

### 2.1 健康检查项定义

每条检查项包含：检查名称、检查方法、通过条件、失败等级。

| 编号 | 检查项 | 检查方法 | 通过条件 | 失败等级 |
|------|--------|---------|---------|---------|
| C01 | open-mem CLI 可用性 | 执行 `open-mem --help` | 返回码 0，输出包含 "open-mem" | FAIL |
| C02 | 数据目录可读性 | stat() 目录和内部文件 | 目录存在且可读 | FAIL |
| C03 | FAISS 索引完整性 | `faiss.read_index()` 加载 | 加载成功，返回有效 IndexIDMap | FAIL |
| C04 | SQLite 数据库完整性 | sqlite3 连接 + `PRAGMA integrity_check` | PRAGMA 返回 "ok" | FAIL |
| C05 | FAISS vs SQLite 一致性 | 对比 FAISS `ntotal` 与 SQLite `COUNT(*)` | 两者数值相等 | WARN |
| C06 | 记忆数量健康 | 统计总记忆数 + 压缩比例 | 总记忆数 >= 0（无硬性下限） | INFO |
| C07 | 磁盘空间 | 统计数据目录所在分区的可用空间 | 可用空间 > 100MB | WARN |
| C08 | Embedding 服务连通性 | 向 embedding_base_url 发送轻量请求 | 200 响应，返回合法向量 | WARN |
| C09 | 最近操作时间 | 查询 SQLite 中最新的 created_at | 有最近 7 天内的记录 | INFO |
| S01 | contradiction-finder 健康 | pip show + CLI --help + import + 版本对比 | 全部通过（未安装则为 FAIL） | FAIL |
| S02 | gap-detector 健康 | 同上 | 同上 | FAIL |
| S03 | hypothesis-generator 健康 | 同上 | 同上 | FAIL |
| S04 | knowledge-linker 健康 | 同上 | 同上 | FAIL |
| S05 | knowledge-synthesis 健康 | 同上 | 同上 | FAIL |

### 2.2 工作流程

1. 检查 open-mem CLI 是否可用（C01）
2. 自动发现数据目录（优先项目级 `.open-mem/`，回退 `~/.open-mem/data/`）
3. 依次执行 C02-C09 各项检查，每条独立执行，互不阻塞
4. 汇总所有检查结果，输出结构化健康报告（JSON / Markdown）
5. 报告包含：总体健康状态（HEALTHY / DEGRADED / CRITICAL）、每条检查项的明细、整体摘要

### 2.3 总体健康状态判定规则

- **HEALTHY**：所有检查项为 PASS
- **DEGRADED**：存在 WARN 级别失败，但无 FAIL
- **CRITICAL**：存在任意 FAIL 级别失败

---

## 3. CLI 接口定义

### 3.1 命令

```bash
open-mem-doctor [OPTIONS]
```

### 3.2 参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `--output` | str | 输出格式：json 或 markdown | json |
| `--open-mem-path` | str | open-mem 可执行文件路径 | open-mem |
| `--data-dir` | str | 数据目录（不指定则自动检测） | 自动 |
| `--checks` | str | 逗号分隔的检查项列表（如 "C01,C02" 或 "S01,S02"） | all |
| `--verbose` | flag | 显示详细诊断信息 | False |
| `--json` | flag | 强制 JSON 输出 | False |

### 3.3 输出格式

#### JSON 输出

```json
{
  "scan_time": "2026-05-16T14:00:00Z",
  "data_dir": "/path/to/.open-mem",
  "overall_status": "DEGRADED",
  "summary": {
    "total": 14,
    "passed": 12,
    "warned": 1,
    "failed": 1
  },
  "checks": [
    {
      "id": "C01",
      "name": "open-mem CLI 可用性",
      "status": "PASS",
      "message": "open-mem v1.0.0 可用"
    },
    {
      "id": "C07",
      "name": "磁盘空间",
      "status": "WARN",
      "message": "数据目录所在分区可用空间 45MB，低于 100MB 建议值"
    },
    {
      "id": "C04",
      "name": "SQLite 数据库完整性",
      "status": "FAIL",
      "message": "PRAGMA integrity_check 返回: ** 数据库损坏 **",
      "fix": "建议从备份恢复 metadata.db，或重新 open-mem init"
    },
    {
      "id": "S01",
      "name": "contradiction-finder",
      "status": "PASS",
      "message": "dierdanao 1.0.0, CLI OK, import OK"
    }
  ]
}
```

#### Markdown 输出

```markdown
## open-mem 健康诊断报告

**扫描时间**: 2026-05-16T14:00:00Z
**数据目录**: /path/to/.open-mem
**总体状态**: DEGRADED（12/14 通过，1 警告，1 失败）

| 编号 | 检查项 | 状态 | 信息 |
|:---|:---|:---|:---|
| C01 | open-mem CLI | PASS | v1.0.0 可用 |
| C04 | SQLite 数据库 | FAIL | PRAGMA integrity_check 返回数据库损坏 |
| C07 | 磁盘空间 | WARN | 可用 45MB |

### 修复建议

- **C04 (FAIL)**: 建议从备份恢复 metadata.db，或重新 open-mem init
- **C07 (WARN)**: 磁盘空间不足 100MB，建议清理或迁移数据目录

> **提示**：以上为机器检测结果，请结合实际情况判断是否需要采取修复措施。
```

---

## 4. 配置与环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPEN_MEM_PATH` | open-mem 可执行文件路径 | open-mem |
| `OPENMEM_DATA_DIR` | open-mem 数据目录（覆盖自动检测） | 自动检测 |

仅此两个环境变量，无 LLM 相关配置。

---

## 5. AI Agent 分析指引

1. **解读诊断报告**：关注 `overall_status`。CRITICAL 需立即处理，DEGRADED 建议关注，HEALTHY 则正常
2. **处理 FAIL 项**：查看 `fix` 字段获取修复建议，可提供具体的命令指引
3. **处理 WARN 项**：作为预防性建议向用户提出
4. **不调用任何外部 API**，完全使用你自身的推理能力

---

## 6. 需求清单

- **DOCTOR-001**: 全部 PASS — `overall_status` 为 HEALTHY
- **DOCTOR-002**: 部分 FAIL — 模拟 FAISS 损坏，C03 返回 FAIL，总体 CRITICAL
- **DOCTOR-003**: 部分 WARN — 模拟磁盘空间不足，C07 返回 WARN，总体 DEGRADED
- **DOCTOR-004**: 全部 Skill 在线 — S01-S05 全部 PASS
- **DOCTOR-005**: Skill 未安装 — 对应 S 项返回 FAIL
- **DOCTOR-006**: open-mem CLI 不可用 — C01 返回 FAIL 并给出清晰错误提示
- **DOCTOR-007**: 空库 — 无记忆时 C06 返回正常报告（INFO/PASS），不崩溃
- **DOCTOR-008**: `--checks` 过滤 — 指定 "C01,C02" 时只输出这两项
- **DOCTOR-009**: JSON 输出 — 含 checks、overall_status、summary，FAIL 项含 fix
- **DOCTOR-010**: Markdown 输出 — 含表格和提示语
- **DOCTOR-011**: Skill 版本不匹配 — S 项返回 WARN（待补充测试）

---

## 7. 测试映射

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

---

## 8. 测试要求

### 8.1 单元测试

| 测试模块 | 测试内容 | 覆盖率要求 |
|---------|---------|-----------|
| `test_cli.py` | 参数解析、--output 切换、--checks 过滤、JSON/Markdown 输出 | 100% |
| `test_checks.py` | 各项健康检查的独立逻辑（含 mock FAISS/SQLite 异常场景） | 95% |
| `test_integration.py` | 调用真实 open-mem（或 mock），端到端验证报告结构 | 90% |

---

## 9. 交付物清单

| 文件 | 项目路径 | 说明 |
|------|---------|------|
| `open_mem_doctor/cli.py` | `src/dierdanao/open_mem_doctor/cli.py` | CLI 入口，typer 实现，包含 C01-C09 + S01-S05 |
| `open_mem_doctor/checks.py` | `src/dierdanao/open_mem_doctor/checks.py` | 各项健康检查的实现（含通用 check_skill_health 函数） |
| `open_mem_doctor/models.py` | `src/dierdanao/open_mem_doctor/models.py` | 检查结果数据类 |
| `SKILL.md` | `src/dierdanao/skills/open-mem-doctor/SKILL.md` | AI Agent Skill 文件 |
| `tests/` | `tests/test_open_mem_doctor/` | 单元测试与集成测试 |

---

## 10. 验收标准

- `open-mem-doctor --output json` 返回合法 JSON，包含 checks 和 overall_status
- 每条 check 包含 id、name、status、message，FAIL 项额外包含 fix
- overall_status 根据 FAIL / WARN 数量正确计算（HEALTHY / DEGRADED / CRITICAL）
- C01 在 open-mem 不可用时返回 FAIL + 非零退出码
- C03 在 FAISS 损坏时返回 FAIL，不崩溃
- C04 在 SQLite 损坏时返回 FAIL，不崩溃
- `--checks "C01"` 只输出指定的检查项
- `--output markdown` 生成可读表格
- 无任何网络请求发生（除 C08 Embedding 连通性检查外）
