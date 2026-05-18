# 🚀 DeepSeek Chat → Obsidian MD

将 DeepSeek / ChatGPT 等 AI 平台导出的 JSON 聊天记录，**批量转换为 Obsidian Markdown 文件**。保留对话时间戳、多轮结构、AI 思考链。

## 📦 项目概览

```
deepseek-chat-to-obsidian/
├── README.md              ← 你正在看这个
├── SKILL.md               ← WorkBuddy / Claude Code skill 定义
└── scripts/
    └── convert.py         ← 核心转换脚本
```

## 🎯 核心功能

- **批量转换** — 一次处理整个 `conversations.json`（数百条对话）
- **对话树遍历** — 自动选择最长子树作为主路径，跳过被放弃的重新生成分支
- **YAML frontmatter** — 生成符合 Obsidian 标准的文件头（日期/标题/标签）
- **思考链保留** — AI 的 `RESPONSE` fragments 完整保留
- **多平台兼容** — 支持 DeepSeek、ChatGPT（相同 `mapping` 树结构的 JSON 导出）

## ⚡ 快速开始

### 前置条件

- Python 3.x
- 从 AI 平台导出的 `conversations.json` 文件

### 独立使用（不依赖 WorkBuddy）

```bash
python scripts/convert.py /path/to/conversations.json /path/to/output_dir
```

### 作为 WorkBuddy Skill 使用

在 WorkBuddy 中直接触发：

```
/deepseek-to-obsidian              # 交互式指定路径
/deepseek-to-obsidian <json> <out>  # 直接指定路径
/chat2obsidian                      # ChatGPT 导出（同格式）
```

## 📂 数据格式说明

源 JSON 结构（DeepSeek / ChatGPT 通用）：

```json
{
  "id": "uuid",
  "title": "对话标题",
  "inserted_at": "2025-01-30T10:38:57+08:00",
  "mapping": {
    "root": { "parent": null, "children": ["node_1"], "message": null },
    "node_1": {
      "parent": "root",
      "children": ["node_2"],
      "message": {
        "fragments": [
          { "type": "REQUEST",  "content": "用户提问..." },
          { "type": "RESPONSE", "content": "AI 回答..." }
        ]
      }
    }
  }
}
```

## 📄 输出格式

每条对话生成一个 `.md` 文件，文件名格式：`YYYY-MM-DD_HH-MM 标题.md`

```markdown
---
date: 2025-01-30T10:38:57.316000+08:00
title: "对话标题"
id: 9f0e4c33-a9c1-4e38-8a24-f5b24e4ea4e4
source: deepseek
tags: [deepseek, chat]
---

# 对话标题

> **用户** `10:38`
用户消息内容...

---

> **AI** `10:38`
AI 回复内容...

---
```

## 🧠 核心算法：最长子树策略

`mapping` 本质是 **对话树**——当存在分支（多个 AI 回复对应同一用户消息）时，我们使用 **最长子树策略** 选择主路径：

1. 从 `root` 节点出发
2. 对当前节点的每个子节点，递归计算其子树深度
3. 选择子树深度最大的子节点作为下一步
4. 叶子节点深度 = 1；有子节点 = 1 + max(children_depth)
5. 沿路径收集每个节点的 `message.fragments`

**设计意图**：用户实际继续对话的分支通常子树最深，被放弃的重新生成分支较浅。

## 🔌 平台适配

| 来源 | 自动检测 | 需注意 |
|------|---------|--------|
| DeepSeek | ✅ 关键词匹配 | 原生支持 |
| ChatGPT | ✅ `chatgpt`/`openai` 路径匹配 | 同 mapping 结构，`source: chatgpt` |
| Claude | ❌ 需检查 | 可能 fragments 结构不同 |
| 豆包 | ❌ 不适用 | 格式完全不同 |

## 🐛 常见问题

| 症状 | 原因 | 解决 |
|------|------|------|
| 文件名乱码 | PowerShell 编码问题 | 用 Python/Bash 执行 |
| 部分对话丢失 | 最长子树策略自动过滤分支 | 设计行为，只导主路径 |
| 空文件生成 | mapping 中无 messages 节点 | 脚本自动跳过 |
| 文件名截断 | Windows 260 字符限制 | 标题截断至 80 字符 + 日期前缀 |

## 📜 许可

MIT — 自由使用、修改、分发。
