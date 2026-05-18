"""
DeepSeek / ChatGPT JSON chat record → Obsidian Markdown converter.

Usage:
    python convert.py <conversations.json> <output_directory>

Supports:
    - DeepSeek exported conversations.json (same mapping tree as ChatGPT)
    - Multi-turn conversations with YAML frontmatter
    - Branch/fork handling via longest-subtree primary path selection
    - Thinking chain (chain-of-thought) preservation
"""

import json
import os
import re
import sys
from pathlib import Path


def get_subtree_depth(node_id, mapping):
    node = mapping.get(node_id)
    if not node or not node.get("children"):
        return 1
    max_child = 0
    for child_id in node["children"]:
        d = get_subtree_depth(child_id, mapping)
        if d > max_child:
            max_child = d
    return 1 + max_child


def get_conversation_messages(mapping):
    messages = []
    current_id = "root"
    visited = set()

    while True:
        node = mapping.get(current_id)
        if not node:
            break

        msg = node.get("message")
        if msg and msg.get("fragments"):
            messages.append({
                "id": node["id"],
                "fragments": msg["fragments"],
                "timestamp": msg.get("inserted_at", "")
            })

        children = node.get("children", [])
        if not children:
            break

        best_child = None
        max_depth = -1
        for child_id in children:
            if child_id in visited:
                continue
            depth = get_subtree_depth(child_id, mapping)
            if depth > max_depth:
                max_depth = depth
                best_child = child_id

        if not best_child:
            break
        visited.add(best_child)
        current_id = best_child

    return messages


def sanitize_filename(name):
    name = re.sub(r'[<>:"/\\|?*]', '-', name)
    name = re.sub(r'\s+', ' ', name)
    name = name.replace('\r', '').replace('\n', ' ')
    if len(name) > 80:
        name = name[:80]
    name = name.strip()
    if not name:
        name = "untitled"
    return name


def detect_source(json_path):
    """Try to detect the source platform from path or content."""
    path_lower = json_path.lower()
    if "deepseek" in path_lower:
        return "deepseek"
    if "chatgpt" in path_lower:
        return "chatgpt"
    if "openai" in path_lower:
        return "chatgpt"
    return "ai-chat"


def main():
    if len(sys.argv) < 3:
        print("Usage: python convert.py <conversations.json> <output_directory>")
        sys.exit(1)

    json_path = sys.argv[1]
    target_dir = sys.argv[2]

    if not os.path.exists(json_path):
        print(f"ERROR: JSON file not found: {json_path}")
        sys.exit(1)

    source = detect_source(json_path)
    os.makedirs(target_dir, exist_ok=True)

    print(f"Source: {json_path}")
    print(f"Target: {target_dir}")
    print(f"Platform: {source}")
    print("Loading JSON...")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"Total conversations: {len(data)}")

    count = 0
    errors = []

    for conv in data:
        count += 1
        try:
            messages = get_conversation_messages(conv.get("mapping", {}))
            if not messages:
                continue

            title = sanitize_filename(conv.get("title", "untitled"))
            dt = conv.get("inserted_at", "")
            m = re.match(r'^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})', dt)
            if m:
                date_prefix = f"{m.group(1)}_{m.group(2)}-{m.group(3)}"
            else:
                date_prefix = "0000-00-00_00-00"

            filename = f"{date_prefix} {title}.md"
            filepath = os.path.join(target_dir, filename)

            lines = []
            lines.append("---")
            lines.append(f"date: {conv.get('inserted_at', '')}")
            escaped_title = conv.get("title", "").replace('"', '\\"')
            lines.append(f"title: \"{escaped_title}\"")
            lines.append(f"id: {conv.get('id', '')}")
            lines.append(f"source: {source}")
            lines.append(f"tags: [{source}, chat]")
            lines.append("---")
            lines.append("")
            lines.append(f"# {conv.get('title', 'untitled')}")
            lines.append("")

            for msg in messages:
                for frag in msg["fragments"]:
                    ts = msg["timestamp"]
                    m2 = re.search(r'T(\d{2}:\d{2})', ts)
                    time_str = m2.group(1) if m2 else ""

                    if frag.get("type") == "REQUEST":
                        lines.append(f"> **用户** `{time_str}`")
                    else:
                        lines.append(f"> **AI** `{time_str}`")
                    lines.append("")
                    lines.append(frag.get("content", ""))
                    lines.append("")
                    lines.append("---")
                    lines.append("")

            with open(filepath, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))

            if count % 100 == 0:
                print(f"  Processed {count}/{len(data)}...")

        except Exception as e:
            errors.append(f"{conv.get('id', 'unknown')}: {e}")

    # Summary
    files = sorted([f for f in os.listdir(target_dir) if f.endswith('.md')])
    total_size = sum(os.path.getsize(os.path.join(target_dir, f)) for f in files)

    print(f"\nDone!")
    print(f"  Total:       {count}")
    print(f"  Converted:   {len(files)}")
    print(f"  Errors:      {len(errors)}")
    print(f"  Total size:  {total_size / (1024*1024):.2f} MB")

    if errors:
        print(f"\nErrors (first 10):")
        for e in errors[:10]:
            print(f"  {e}")

    # Date range
    dates = []
    for f in files:
        m = re.match(r'^(\d{4}-\d{2}-\d{2})', f)
        if m:
            dates.append(m.group(1))
    if dates:
        dates_sorted = sorted(set(dates))
        print(f"  Date range:  {dates_sorted[0]} ~ {dates_sorted[-1]}")


if __name__ == "__main__":
    main()
