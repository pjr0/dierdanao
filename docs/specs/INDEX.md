# dierdanao Spec Index

> AI Agent 工作指引：在开发新功能或修改现有功能前，先阅读此索引确定涉及哪些 spec 文件。
> 然后阅读对应 spec 文件获取完整需求，**任何实现（含 TDD 测试）前必须先经过 spec 审核**。

## 流程

```
你提需求 → AI 写/改 spec → 你审核 spec + 核对需求编号覆盖 → AI 按 TDD 实现 → 提交
```

### 详细步骤

1. **定位范围**：阅读此 INDEX.md，找到涉及的功能模块
2. **创建或更新 spec**：
   - 新功能 → 在 `docs/specs/` 创建 `<feature-name>.md`
   - 现有功能变更 → 更新对应的 `.md` 文件
3. **需求编号**：每条可测试的需求用 `模块-序号` 格式编号（如 `UNINSTALL-001`）
4. **你审核 spec**：确认需求准确完整
5. **覆盖核对**（TDD 前的必检步骤，用 # 注释匹配而非扫描测试代码）：

   ```bash
   # 列出 spec 中所有需求编号（去重）
   grep -o '[A-Z]\+-[0-9]\+' docs/specs/<feature>.md | sort -u

   # 列出测试中引用的编号
   grep -oP '# \K[A-Z]+-[0-9]+' tests/test_<feature>*.py | sort -u

   # 对比：diff 无输出 = 全覆盖
   diff <(grep -o '[A-Z]\+-[0-9]\+' docs/specs/<feature>.md | sort -u) \
        <(grep -oP '# \K[A-Z]+-[0-9]+' tests/test_<feature>*.py | sort -u) \
        && echo "✓ Full coverage"
   ```

   **要求**：`diff` 无差异，或差异经你确认合理。
   **不要求通篇扫描测试代码来判断覆盖。**

6. **TDD 实现**：Red → Green → Refactor，按 spec 需求逐个实现
7. **提交包含 spec + 测试 + 实现代码**

### 新增模块时的操作

```
1. 创建 docs/specs/<new-feature>.md
2. 在此 INDEX.md 中新增一行
3. 之后按上述流程操作
```

---

## Spec 文件清单

| 模块 | 文件 | 状态 | 说明 |
|------|------|------|------|
| dierdanao CLI | `dierdanao-cli.md` | draft | CLI 管理工具集：init（部署）、uninstall（卸载）、update（自动更新） |
| AI Agent 自主安装 | `ai-auto-install.md` | stable | AI-INSTALL.md + install.sh + README 协同实现一键自主安装 |
| dierdanao init | `dierdanao-init.md` | planned | 部署 skill 到 AI 工具目录 |
| open-mem | `open-mem.md` | stable | 核心记忆引擎（CRUD、压缩、去重、索引修复） |
| open-mem-client | `open-mem-client.md` | stable | Python 客户端库（subprocess + retry + 类型安全） |
| open-mem-doctor | `open-mem-doctor.md` | stable | 14 项健康诊断检查 |
| contradiction-finder | `contradiction-finder.md` | stable | 语义矛盾检测 |
| gap-detector | `gap-detector.md` | stable | 知识空白扫描 |
| hypothesis-generator | `hypothesis-generator.md` | stable | 假设生成 |
| knowledge-linker | `knowledge-linker.md` | stable | 语义关联查询 |
| knowledge-synthesis | `knowledge-synthesis.md` | stable | 知识合成 |
| PyPI 发布 | `pypi-publish.md` | draft | 打包上传 PyPI，为自动更新建立标准分发渠道 |
