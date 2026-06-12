# 用例 1：构建你的个人知识库

> 让 AI 帮你记住一切重要信息，随时可以检索。

## 场景

你正在记录生活中的各种观察和经验——健身心得、睡眠规律、烹饪技巧。你希望有个"外脑"来存储和检索这些知识，不需要自己整理分类。

## 步骤

### 1. 添加记忆

让 AI Agent 帮你记下每次想保留的信息：

```bash
open-mem add "深蹲时膝盖可以超过脚尖——这个限制取决于个体骨骼比例和训练目标" --json
open-mem add "每公斤体重摄入1.6-2.2克蛋白质有助于肌肉合成" --json
open-mem add "HIIT训练后的EPOC效应能让身体在运动结束后持续燃脂数小时" --json
```

### 2. 检索记忆

当你需要回忆时，语义搜索会自动找到相关内容，不需要精确匹配关键词：

```bash
open-mem search "运动后代谢" --top-k 3 --json
```

即使你只记得"运动"和"代谢"这样的片段，也能找到 EPOC 那条记忆。

### 3. 查看所有记忆

```bash
open-mem list --recent 20 --json
```

### 4. 更新或删除

```bash
# 更新
open-mem update --id mem_xxx --content "更正后的内容" --json

# 删除
open-mem delete --id mem_xxx --json
```

## AI Agent 对话示例

```
用户："记住，空腹有氧可能更适合减脂，但强度需要控制"
AI → open-mem add "空腹有氧可能更适合减脂，但强度需要控制在中等以下" --json

用户："我之前记过关于减脂的内容吗？"
AI → open-mem search "减脂" --top-k 3 --json
→ "有的，你之前记录过：'HIIT训练后的EPOC效应能持续燃脂' 和 '空腹有氧可能更适合减脂'"
```
