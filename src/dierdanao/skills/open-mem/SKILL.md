---
name: open-mem
description: 通过 open-mem CLI 与本地 FAISS 记忆引擎交互
version: 2.1.0
---

# open-mem

## 前置条件

- `open-mem` CLI 已安装（`pip install open-mem`），环境变量已正确配置
- Embedding 服务运行中（默认 `http://localhost:8080/v1`），可通过 `OPENMEM_EMBEDDING_BASE_URL` 配置

## 存储模式

### 项目级模式（推荐）

每个项目拥有独立的记忆库，在项目根目录创建 `.open-mem/` 后，open-mem 自动发现并使用它：

```bash
mkdir -p .open-mem && open-mem init --data-dir .open-mem
```

之后在此项目目录下运行的所有 open-mem 命令（含卫星工具）都会自动读写本项目记忆。

### 全局模式（默认回退）

记忆存储在 `~/.open-mem/data/`，所有项目共享同一个记忆池。

### 自动检测顺序

1. `OPENMEM_DATA_DIR` 环境变量（显式覆盖）
2. 从当前工作目录向上遍历，找到存在的 `.open-mem/` 目录（项目级）
3. 回退到 `~/.open-mem/data/`（全局模式）

## 命令

### 添加记忆
- 命令: `open-mem add "<content>" --meta '<metadata_json>' --json`
- 跳过重复检查: `open-mem add "<content>" --no-dedup --json`

### 语义搜索
- 命令: `open-mem search "<query>" --top-k <top_k> --json`

### 删除 / 更新
- `open-mem delete --id <memory_id> --json`
- `open-mem update --id <memory_id> --content "<new_content>" --json`

### 列出记忆
- 最近 N 条: `open-mem list --recent <count> --json`

### 压缩记忆
- `open-mem compress --topic "<topic>" --json`
- 保留原始: `open-mem compress --topic "<topic>" --keep-originals --json`
- 注意：不调用外部 LLM，压缩结果是原始记忆中的一条，非生成式摘要

### 重建索引（修复 FAISS / SQLite 同步）
- `open-mem reindex --json`
- 用途：当 embedding 服务崩溃导致 FAISS 与 SQLite 不一致时，从 SQLite 重建 FAISS 索引

### 查看压缩溯源
- `open-mem inspect --id <memory_id> --json`
- 输出：基本信息 + 压缩来源链路（递归追溯）

### 保护记忆（不可压缩）
- `open-mem add "核心概念" --meta '{"compressible":false}' --json`

### 统计
- `open-mem stats --json`

## 使用示例

项目 A（Android）：
```bash
open-mem add "Android Activity 生命周期 onStart 在 onResume 之前调用" --json
open-mem search "Activity 生命周期" --top-k 3 --json
```

切换到项目 B（心理学）：
```bash
cd /path/to/psychology-project
mkdir -p .open-mem && open-mem init --data-dir .open-mem --json
open-mem add "皮亚杰认知发展理论四个阶段" --json
open-mem search "认知发展" --top-k 5 --json
```

两项目的 `.open-mem/` 彼此独立，互不干扰。
