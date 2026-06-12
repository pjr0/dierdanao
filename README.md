# dierdanao — Second Brain（第二大脑）

**通用本地记忆引擎生态系统**，基于 FAISS + SQLite 构建，由 AI Coding Agent（OpenCode / Claude Code / Pi）编排驱动。所有数据 100% 本地存储，无需任何云端依赖。

## 快速安装

### 方式一：AI 自主安装（推荐）

将以下提示词粘贴到你的 AI Coding Agent 中：

> 请帮我完成以下步骤：
> 1. 克隆仓库：`git clone https://github.com/你的用户名/dierdanao.git && cd dierdanao`
> 2. 运行安装脚本：`bash install.sh`
> 3. 部署技能文件：`dierdanao init`
> 4. 验证安装：`open-mem-doctor --output json`
>
> **关于第 3 步的技能部署**：
> - 如果用户只说"帮我安装"，请判断你自己是哪个 AI Agent（Claude Code / OpenCode / Pi），然后安装到自身
> - 如果用户指定了工具（如"安装到 Pi"），请忽略自身身份，安装到指定工具
>
> **如果遇到权限错误**：尝试在命令前加 `sudo`，或检查目录权限

### 方式二：手动安装

```bash
git clone https://github.com/你的用户名/dierdanao.git
cd dierdanao
bash install.sh
dierdanao init
```

## 组件一览

| 模块 | CLI 命令 | 功能 |
|---|---|---|
| **open-mem** | `open-mem` | 持久化语义记忆引擎，FAISS 向量索引 + SQLite 元数据 |
| **open-mem-client** | （库） | Python 类型安全客户端，封装 open-mem CLI 调用 |
| **open-mem-doctor** | `open-mem-doctor` | 14 项健康检查：引擎 + 工具链 |
| **contradiction-finder** | `contradiction-finder` | 通过语义相似度检测知识矛盾 |
| **gap-detector** | `gap-detector` | 通过聚类分析发现知识空白 |
| **hypothesis-generator** | `hypothesis-generator` | 从记忆模式中挖掘潜在假设 |
| **knowledge-linker** | `knowledge-linker` | 发现知识条目之间的语义关联 |
| **knowledge-synthesis** | `knowledge-synthesis` | 聚合关联记忆供综合推理 |

## 数据存储

支持两种存储模式：

- **项目级**（推荐）：在项目目录下创建 `.open-mem/`，open-mem 会自动从当前目录向上查找并使用它
- **全局回退**：`~/.open-mem/data/`，当未检测到项目级 `.open-mem/` 时使用

可通过环境变量 `OPENMEM_DATA_DIR` 覆盖数据目录。

## 配置

编辑 `~/.open-mem/config.yaml`：

```yaml
embedding:
  base_url: http://localhost:8080/v1
  model: default
  api_key: sk-noop

memory:
  compression_threshold: 50
  dedup_threshold: 0.92
  dedup_strategy: merge
```

也支持环境变量覆盖（优先级高于配置文件）：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `OPENMEM_DATA_DIR` | 自动检测 | 数据存储目录 |
| `OPENMEM_EMBEDDING_BASE_URL` | `http://localhost:8080/v1` | Embedding API 地址 |
| `OPENMEM_EMBEDDING_MODEL` | `default` | Embedding 模型名称 |
| `OPENMEM_EMBEDDING_API_KEY` | `sk-noop` | API 密钥 |
| `OPENMEM_DEDUP_THRESHOLD` | `0.92` | 去重相似度阈值 |
| `OPENMEM_DEDUP_STRATEGY` | `merge` | 去重策略 |
| `OPENMEM_ENABLE_TIME_DECAY` | `false` | 启用时间衰减 |

## 许可证

MIT
