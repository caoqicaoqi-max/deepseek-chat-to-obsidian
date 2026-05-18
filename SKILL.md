---
name: deepseek-to-obsidian
description: |
  将 DeepSeek / ChatGPT 等 AI 平台导出的 JSON 聊天记录批量转换为 Obsidian Markdown 文件。
  支持对话树分支遍历、多轮对话、思考链保留。生成带 YAML frontmatter 的 .md 文件。
  触发方式：/deepseek-to-obsidian、/导入deepseek、/ds2obsidian、/chat2obsidian
  支持平台：DeepSeek, ChatGPT (相同 mapping 树结构的 JSON 导出)
---

# DeepSeek JSON → Obsidian Markdown

Batch convert exported AI chat JSON records to Obsidian-friendly Markdown files with YAML frontmatter.

## 使用方式

```
/deepseek-to-obsidian                          # 交互式指定路径
/deepseek-to-obsidian <json路径> <输出目录>     # 直接指定路径
/chat2obsidian                                  # ChatGPT 导出也适用（同格式）
```

## 触发关键词

- `/deepseek-to-obsidian`
- `/导入deepseek`
- `/ds2obsidian`
- `/chat2obsidian`
- "将 DeepSeek 聊天记录导入 Obsidian"
- "将 ChatGPT 聊天记录导入 Obsidian"

## 何时使用

- 用户从 DeepSeek / ChatGPT 下载了聊天记录 JSON，想导入 Obsidian
- 数据格式为包含 `mapping` 树结构的 JSON（DeepSeek 与 ChatGPT 导出格式相同）
- 需要保留对话时间戳、多轮对话、AI 思考过程

## 前置条件

- Python 3.x 可用（命令行 `python` 可执行）
- 源 JSON 文件存在且可读
- 目标输出目录存在（若不存在则自动创建）

## 数据格式说明

源 JSON 结构：
```
conversations.json → Array of:
  {
    id: UUID,
    title: string,
    inserted_at: ISO 8601,
    updated_at: ISO 8601,
    mapping: {
      "root": { parent: null, children: [...], message: null },
      "1": {
        parent: "root",
        children: ["2"],
        message: {
          fragments: [
            { type: "REQUEST", content: "用户消息" },
            { type: "RESPONSE", content: "AI回复" }
          ]
        }
      },
      ...
    }
  }
```

## 代理协议

当此 skill 被触发时，严格按照以下步骤执行：

### Step 1 — 确认路径

如果用户提供了源 JSON 路径和目标目录，直接使用。
如果未提供，询问用户：

1. 源 JSON 文件路径（DeepSeek 导出目录中的 `conversations.json`）
2. 目标 Obsidian 目录

### Step 2 — 验证源文件

```bash
python -c "
import os, json
path = r'<JSON_PATH>'
assert os.path.exists(path), f'File not found: {path}'
data = json.load(open(path, 'r', encoding='utf-8'))
print(f'Valid JSON. Conversations: {len(data)}')
item = data[0]
print(f'First title: {item.get(\"title\", \"N/A\")[:60]}')
print(f'Has mapping: {\"mapping\" in item}')
"
```

将 `<JSON_PATH>` 替换为用户提供的实际路径。

如果文件不存在或格式无效，报告错误并停止。

### Step 3 — 准备目标目录

```bash
python -c "
import os
target = r'<TARGET_DIR>'
os.makedirs(target, exist_ok=True)
print(f'Target ready: {target}')
"
```

### Step 4 — 执行转换脚本

使用 `scripts/convert.py` 执行转换：

```bash
python "<SKILL_DIR>/scripts/convert.py" "<JSON_PATH>" "<TARGET_DIR>"
```

其中 `<SKILL_DIR>` = `~/.claude/skills/deepseek-to-obsidian`

### Step 5 — 验证结果

```bash
python -c "
import os
target = r'<TARGET_DIR>'
files = [f for f in os.listdir(target) if f.endswith('.md')]
total = len(files)
size_mb = sum(os.path.getsize(os.path.join(target, f)) for f in files) / (1024*1024)
print(f'Output: {total} .md files, {size_mb:.2f} MB')
# Show first 5
for f in sorted(files)[:5]:
    print(f'  {f}')
"
```

### Step 6 — 报告结果

向用户汇报：
- 转换的对话数量
- 输出文件总大小
- 时间范围（最早和最晚对话的日期）
- 任何错误（如有）
- 输出格式示例

## 输出格式

每个 `.md` 文件：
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

> **DeepSeek** `10:38`
AI 回复内容...

---
```

## 核心算法：对话树遍历

mapping 是树形结构。当存在分支（多个 RESPONSE 对应同一 REQUEST）时，使用 **最长子树策略** 选择主对话路径：

1. 从 `root` 节点开始
2. 对当前节点的每个子节点，递归计算其子树深度
3. 选择子树深度最大的子节点作为主路径下一步
4. 叶子节点深度 = 1，有子节点 = 1 + max(children_depth)
5. 收集路径上每个节点的 `message.fragments`

此算法确保跟随用户实际继续对话的主分支，而非被放弃的重新生成分支。

## 适配新平台

如果遇到相同 mapping 结构但不同来源的 JSON：

| 来源 | 差异 | 需修改 |
|------|------|--------|
| ChatGPT | `source: chatgpt` | frontmatter 的 source 字段 |
| Claude | 可能不同的 fragments 结构 | 检查 type/content 字段名 |
| 豆包 | 格式完全不同 | 不适用此 skill，请用 `/ai-chat-export` |

## 常见问题

| 症状 | 原因 | 解决 |
|------|------|------|
| 文件名为乱码 | PowerShell 编码问题 | 用 Python/Bash 执行，不用 PowerShell |
| 部分对话丢失分支 | 使用了最长子树策略 | 被放弃的分支是设计行为——只导出主路径 |
| 文件内容出现空对话 | mapping 中无 messages | 脚本自动跳过 |
| 文件名过长被截断 | Windows 260 字符限制 | 标题截断至 80 字符 + 日期前缀 |

## 脚本位置

转换脚本位于：`~/.claude/skills/deepseek-to-obsidian/scripts/convert.py`
