# 🧠 dierdanao — Second Brain（第二大脑）

**你的 AI 外脑。** 一个完全本地运行、不依赖任何云服务的个人知识引擎。让你的 AI Agent（Claude Code / OpenCode / Pi）拥有持久记忆，随时检索、关联、洞察。

```bash
pip install -e . && dierdanao init    # 30 秒上手
```

---

## 为什么你需要它？

每次对话结束，你的 AI 助手就忘了你们讨论过什么。

dierdanao 给它装上了"记忆硬盘"：

- **记住一切**：知识、决策、灵感，语义级存储
- **随时检索**：问一句就能找到，不需要精确匹配
- **自动关联**：发现矛盾、识别空白、生成新想法
- **100% 本地**：数据在你手上，无需联网，零隐私风险

---

## 快速安装

### AI 自主安装（推荐）

将以下提示词直接粘贴给你的 AI 助手：

```
请帮我完成这个安装：
1. `git clone https://gitee.com/pjr0/dierdanao.git && cd dierdanao`
2. `bash install.sh`
3. `dierdanao init` —— 把技能部署到你自己的 skill 目录（如果你是 Claude Code 就部署到 `.claude/skills/`，OpenCode 就 `.opencode/skills/`，Pi 就 `.pi/skills/`）
4. `open-mem-doctor --output json` —— 验证安装是否成功
```

注意：如果第 2 步遇到权限错误，尝试加 sudo。

### 手动安装

```bash
git clone https://gitee.com/pjr0/dierdanao.git
cd dierdanao
bash install.sh      # 自动完成所有安装
dierdanao init       # 部署 AI Agent 技能
```

---

## 8 个工具，一个生态

| 工具 | 用途 | 一句话 |
|------|------|--------|
| **open-mem** 🧩 | 核心记忆引擎 | 存进去、搜出来，一切知识的基础 |
| **open-mem-doctor** 🏥 | 健康诊断 | 14 项检查，一键定位问题 |
| **knowledge-linker** 🔗 | 关联发现 | 新知识进来，自动关联已有记忆 |
| **contradiction-finder** ⚡ | 矛盾检测 | 发现知识库中的观点冲突 |
| **gap-detector** 🕳️ | 空白扫描 | 告诉你该补什么知识 |
| **hypothesis-generator** 💡 | 假设生成 | 从已有知识推导新想法 |
| **knowledge-synthesis** 🧪 | 知识合成 | 聚合主题下的记忆，供 AI 提炼总结 |
| **open-mem-client** 📦 | 客户端库 | 给其他工具调用的 Python SDK |

---

## 使用场景
| 场景 | 推荐工具 | 教程 |
|------|---------|------|
| 构建个人知识库，随时检索 | `open-mem` | [教程](docs/tutorials/01-personal-knowledge-base.md) |
| 发现知识矛盾 | `contradiction-finder` | [教程](docs/tutorials/02-contradiction-detection.md) |
| 识别知识盲区 | `gap-detector` | [教程](docs/tutorials/03-gap-detection.md) |
| 激发新想法 | `hypothesis-generator` | [教程](docs/tutorials/04-hypothesis-generation.md) |

---

## 配置

启动一个本地 Embedding 服务（如 [llama.cpp](https://github.com/ggerganov/llama.cpp)），或使用任意 OpenAI 兼容接口：

```yaml
# ~/.open-mem/config.yaml
embedding:
  base_url: http://localhost:8080/v1
  model: default
  api_key: sk-noop
```

也支持环境变量：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `OPENMEM_EMBEDDING_BASE_URL` | `http://localhost:8080/v1` | Embedding API 地址 |
| `OPENMEM_EMBEDDING_API_KEY` | `sk-noop` | API 密钥 |
| `OPENMEM_DEDUP_THRESHOLD` | `0.92` | 去重阈值 |
| `OPENMEM_ENABLE_TIME_DECAY` | `false` | 启用时间衰减 |

---

## 卸载

```bash
# 移除所有 AI 工具的 skill 文件
dierdanao uninstall

# 移除 skill 的同时删除记忆数据
dierdanao uninstall --purge-data

# 完全移除（skill + 数据 + pip 卸载提示）
dierdanao uninstall --all
```

---

## 许可证

MIT © 2026 pjr0

欢迎 fork 和自定义改造。如果你基于本项目做了有意思的修改，欢迎提 Pull Request 或联系作者交流。
