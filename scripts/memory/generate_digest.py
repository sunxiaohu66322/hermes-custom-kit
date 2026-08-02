#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""generate_digest.py — v2.1 memory_digest.md 轻量摘要生成器

扫描所有胶囊的frontmatter description字段，生成一行摘要。
总长度<=2000字符，超长截断。
先写临时文件再atomic rename，保证一致性。

用法:
    python generate_digest.py
"""
import re
import os
import sys
from pathlib import Path
from datetime import date

sys.path.insert(0, str(Path(__file__).parent))
from mem_lock import atomic_write

MEMORIES_DIR = Path(__file__).parent.parent.parent / "memories"
DIGEST_FILE = MEMORIES_DIR / "memory_digest.md"
MAX_CHARS = 2000

# 跳过的文件
SKIP_FILES = {"INDEX.md", "MEMORY.md", "USER.md", "memory_digest.md"}
SKIP_PREFIXES = ("decay-report-", "shared-memory-system")


def generate():
    """生成memory_digest.md"""
    entries = []

    for md in sorted(MEMORIES_DIR.glob("*.md")):
        if md.name in SKIP_FILES:
            continue
        if any(md.name.startswith(p) for p in SKIP_PREFIXES):
            continue

        try:
            content = md.read_text(encoding="utf-8")

            # 解析frontmatter
            name = md.name
            desc = ""
            decay_type = "derived"
            keyword = md.stem

            # 宽松匹配frontmatter
            m = re.search(r'name:\s*(.+)', content)
            if m:
                keyword = m.group(1).strip()

            m = re.search(r'description:\s*(.+)', content)
            if m:
                desc = m.group(1).strip()[:100]

            m = re.search(r'decayType:\s*(\S+)', content)
            if m:
                decay_type = m.group(1).strip()

            if desc:
                entries.append(f"| {keyword} | {decay_type} | {desc[:80]} | {md.name} |")
        except Exception:
            continue

    # 限制总长度
    header = f"""---
name: memory_digest
description: L1胶囊轻量摘要(自动生成,每天更新)
generated: {date.today()}
---
# Memory Digest (auto-generated)

| keyword | type | description | file |
|---------|------|-------------|------|
"""
    body = "\n".join(entries)

    # 截断到MAX_CHARS
    full = header + body + "\n"
    if len(full) > MAX_CHARS:
        full = full[:MAX_CHARS - 20] + "\n...(truncated)\n"

    # 先写临时文件再atomic rename
    tmp = DIGEST_FILE.with_suffix(".tmp")
    tmp.write_text(full, encoding="utf-8")
    os.replace(str(tmp), str(DIGEST_FILE))

    return len(entries), len(full)


if __name__ == "__main__":
    count, size = generate()
    print(f"OK: memory_digest.md generated, {count} entries, {size} chars")
