---
name: open-mem
description: 通过 open-mem CLI 与本地 FAISS 记忆引擎交互
version: 2.0.0
---

# open-mem Skill

## 前置条件
确保 `open-mem` CLI 已安装（`pip install open-mem`），且环境变量已正确配置。

## 存储模式

open-mem 支持两种存储模式：

### 全局模式（默认）
记忆存储在 `~/.open-mem/data/`，所有项目共享同一个记忆池。

### 项目级模式（推荐）
每个项目拥有独立的记忆库，互不干扰。在项目根目录创建 `.open-mem/` 后，open-mem 会自动发现并使用它，无需任何额外参数。

```bash
# 在项目根目录执行一次
mkdir -p .open-mem && open-mem init --data-dir .open-mem
```

之后在此项目目录下运行的所有 open-mem 命令（包括卫星工具 knowledge-linker、gap-detector 等）都会自动读写本项目记忆。

### 自动检测原理
config.py 中的 `project_data_dir()` 按以下顺序解析数据目录：

1. `OPENMEM_DATA_DIR` 环境变量（显式覆盖）
2. 从当前工作目录向上遍历，找到存在的 `.open-mem/` 目录（项目级）
3. 回退到 `~/.open-mem/data/`（全局模式，用户级默认）

这意味着只要在项目根执行过初始化，`cd` 进项目后所有操作自动定向到项目记忆库。

## 命令映射

### 初始化项目记忆库
```bash
mkdir -p .open-mem && open-mem init --data-dir .open-mem --json
```

### 添加记忆
- 命令: `open-mem add "<content>" --meta '<metadata_json>' --json`
- 返回: JSON 格式的成功/失败信息

### 搜索记忆
- 命令: `open-mem search "<query>" --top-k <top_k> --json`
- 返回: JSON 格式的记忆列表

### 删除记忆
- 命令: `open-mem delete --id <memory_id> --json`

### 更新记忆
- 命令: `open-mem update --id <memory_id> --content "<new_content>" --json`

### 列出最近记忆
- 命令: `open-mem list --recent <count> --json`

### 重建索引（修复 FAISS / SQLite 同步）
- 命令: `open-mem reindex --json`
- 用途: 当 embedding 服务崩溃导致 FAISS 与 SQLite 不一致时，从 SQLite 重建 FAISS 索引
- 行为: 读取全部记忆并重新生成嵌入向量，修复 faiss_id 映射

### 压缩记忆
- 命令: `open-mem compress --topic "<topic>" --json`
- 可选保留原始记忆: `open-mem compress --topic "<topic>" --keep-originals --json`
- 行为: 搜索主题下未压缩的原始记忆 → 分层过滤（跳过 protected 和已压缩的） → 选取语义质心最近的一条作为代表 → 记录 provenance → 默认删除原始记忆
- 注意: 本操作**不调用任何外部 LLM**，完全本地执行。压缩结果是原始记忆中的一条，非生成式摘要。

### 查看记忆压缩溯源
- 命令: `open-mem inspect --id <memory_id> --json`
- 输出: 该记忆的基本信息，若为压缩摘要则展开其来源记忆列表（递归追溯）
- 人类可读模式: 自动以树形结构展示压缩链路

### 添加受保护记忆（不可压缩）
- 在添加时通过 `--meta` 标记 `compressible: false`，该记忆将不会被 compress 命令压缩或删除:
  ```bash
  open-mem add "核心概念：三环模型" --meta '{"compressible":false}' --json
  ```

### 统计信息
- 命令: `open-mem stats --json`

## 使用示例
当在项目 A（Android）中工作时:
```bash
# 已初始化过 .open-mem/，直接使用
open-mem add "Android Activity 生命周期 onStart 在 onResume 之前调用" --json
open-mem search "Activity 生命周期" --top-k 3 --json
```

当切换到项目 B（心理学）时:
```bash
# 先初始化新项目的记忆库
cd /path/to/psychology-project
mkdir -p .open-mem && open-mem init --data-dir .open-mem --json

# 然后正常使用
open-mem add "皮亚杰认知发展理论四个阶段" --json
open-mem search "认知发展" --top-k 5 --json
```

两项目的 `.open-mem/` 彼此独立，互不干扰。
