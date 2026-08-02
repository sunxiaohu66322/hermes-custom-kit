#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""l1_promote.py — L1→L0 上浮机制

将高频使用的 L1 胶囊提升为 L0 铁律（写入 shared_rules.md）。
触发条件：胶囊 hit 数 ≥ 阈值 且 decayType != invariant。

流程：
1. 扫描 L1 胶囊，找 hit ≥ threshold 的候选
2. 提取胶囊的"铁律"部分（触发/判断/行动三行）
3. 追加到 shared_rules.md 的"## 从 L1 上浮的铁律"段
4. 跑 validate_l0_size() 校验 shared_rules.md 不超 3000 字符
5. 超容 → 不上浮，告警
6. 成功 → 标记胶囊 decayType=invariant（永不下放）

用法:
    python l1_promote.py                  # 扫描+报告候选
    python l1_promote.py --execute        # 实际执行上浮
    python l1_promote.py --keyword xxx    # 指定关键词上浮
"""
from __future__ import annotations
import argparse
import re
import sys
from datetime import date
from pathlib import Path

HERMES_ROOT = Path(r"/home/simon/.hermes")
MEMORIES_DIR = HERMES_ROOT / "memories"
SHARED_RULES = MEMORIES_DIR / "shared_rules.md"
PROMOTE_THRESHOLD = 5  # hit ≥ 5 次才考虑上浮
PROMOTE_SECTION_MARKER = "## 从 L1 上浮的铁律（自动生成）"


def scan_candidates():
    """扫描所有 L1 胶囊，返回上浮候选列表"""
    from decay import parse_capsule_frontmatter, get_decay_score
    results = []
    for md in MEMORIES_DIR.glob("*.md"):
        if md.name in ("INDEX.md", "MEMORY.md", "USER.md", "shared_rules.md"):
            continue
        if md.name.startswith("shared-"):
            continue
        try:
            content = md.read_text(encoding="utf-8")
            # 从 frontmatter 或注释提取 hit 数
            hit = 0
            m = re.search(r"hit:\s*(\d+)", content)
            if m:
                hit = int(m.group(1))
            # 提取 decayType
            created, decay_type = parse_capsule_frontmatter(md)
            if decay_type == "invariant":
                continue  # 已经是铁律，跳过
            if hit >= PROMOTE_THRESHOLD:
                results.append({
                    "file": md,
                    "name": md.stem,
                    "hit": hit,
                    "decay_type": decay_type,
                    "created": created,
                })
        except Exception as e:
            print(f"WARN: 跳过 {md.name}: {e}")
    return results


def extract_rule_lines(capsule_path):
    """从胶囊提取 触发/判断/行动 三行作为铁律"""
    content = capsule_path.read_text(encoding="utf-8")
    lines = []
    for line in content.split("\n"):
        stripped = line.strip()
        if stripped.startswith("- 触发:") or stripped.startswith("- 判断:") or stripped.startswith("- 行动:"):
            lines.append(stripped)
    return lines


def promote(capsule_info, dry_run=True):
    """执行上浮：追加到 shared_rules.md + 标记 invariant"""
    rule_lines = extract_rule_lines(capsule_info["file"])
    if not rule_lines:
        return False, "无法提取铁例行"

    entry = f"\n### {capsule_info['name']} (hit={capsule_info['hit']}, {date.today()})\n"
    for line in rule_lines:
        entry += f"{line}\n"

    if dry_run:
        return True, f"[DRY-RUN] 将追加到 shared_rules.md:\n{entry}"

    # 读取 shared_rules.md
    rules_content = SHARED_RULES.read_text(encoding="utf-8")
    # 找到上浮段标记，没有就加
    if PROMOTE_SECTION_MARKER not in rules_content:
        rules_content += f"\n{PROMOTE_SECTION_MARKER}\n"
    # 追加到上浮段末尾
    idx = rules_content.find(PROMOTE_SECTION_MARKER)
    insert_pos = len(rules_content)
    # 找到下一个 ## 段
    next_section = rules_content.find("\n## ", idx + len(PROMOTE_SECTION_MARKER))
    if next_section > 0:
        insert_pos = next_section
    rules_content = rules_content[:insert_pos] + entry + rules_content[insert_pos:]

    # 校验容量
    try:
        from validate_l0 import validate_l0_size
        SHARED_RULES.write_text(rules_content, encoding="utf-8")
        validate_l0_size(SHARED_RULES)
    except Exception as e:
        # 回滚
        SHARED_RULES.write_text(rules_content[:rules_content.find(entry)] + 
                                rules_content[rules_content.find(entry)+len(entry):],
                                encoding="utf-8")
        return False, f"校验失败，已回滚: {e}"

    # 标记胶囊为 invariant
    capsule_content = capsule_info["file"].read_text(encoding="utf-8")
    capsule_content = capsule_content.replace(
        f"decayType: {capsule_info['decay_type']}",
        "decayType: invariant"
    )
    capsule_info["file"].write_text(capsule_content, encoding="utf-8")

    return True, f"已上浮 {capsule_info['name']} 到 shared_rules.md 并标记 invariant"


def main():
    parser = argparse.ArgumentParser(description="L1→L0 上浮机制")
    parser.add_argument("--execute", action="store_true", help="实际执行上浮（默认 dry-run）")
    parser.add_argument("--keyword", type=str, help="指定关键词上浮")
    args = parser.parse_args()

    candidates = scan_candidates()
    if not candidates:
        print("[L1_PROMOTE] 无上浮候选（所有胶囊 hit < 阈值 或已是 invariant）")
        return 0

    print(f"[L1_PROMOTE] 找到 {len(candidates)} 个上浮候选:")
    for c in candidates:
        print(f"  {c['name']:40s} hit={c['hit']} type={c['decay_type']}")

    if args.keyword:
        candidates = [c for c in candidates if args.keyword in c["name"]]
        if not candidates:
            print(f"未找到匹配 '{args.keyword}' 的候选")
            return 1

    for c in candidates:
        ok, msg = promote(c, dry_run=not args.execute)
        print(msg)

    return 0


if __name__ == "__main__":
    sys.exit(main())
