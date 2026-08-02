#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""l2_promote.py — L2→L1 自动提炼：从 Memos traces 提取候选经验进待审核区

流程：
1. 查询 Memos DB 里最近 N 天的高价值 traces（有 tool_use + 有 error/retry 的回合）
2. 用规则提取"碰壁经验"候选（不做 LLM 总结，纯文本匹配）
3. 生成胶囊骨架（用 distill_capsule.py 模板）写入 pending/ 待审核区
4. 主人每周审核 pending/ 目录，确认后手动 promote 到 memories/

不做 LLM 总结的原因：
- Memos traces 可能不可用（历史上停摆过19天）
- LLM 调用需要 API key + 网络，定时任务里不可靠
- 纯规则提取够用：找有 error 的回合 → 提取命令和文件路径 → 生成骨架

用法:
    python l2_promote.py                    # 扫最近7天
    python l2_promote.py --days 14          # 扫最近14天
    python l2_promote.py --dry-run          # 只看不写
    python l2_promote.py --json             # 输出JSON
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

# ---- 路径 ----
HERMES_ROOT = Path(r"/home/simon/.hermes")
MEMOS_DB = HERMES_ROOT / "memos-plugin" / "data" / "memos.db"
PENDING_DIR = HERMES_ROOT / "memories" / "pending"
MEMORIES_DIR = HERMES_ROOT / "memories"

# ---- 候选提取规则 ----
# 一个 trace 如果包含以下关键词，视为"碰壁经验"候选
PAIN_KEYWORDS = [
    "error", "Error", "ERROR",
    "failed", "Failed", "FAILED",
    "exception", "Exception",
    "Traceback",
    "not found", "Not Found",
    "permission denied",
    "timeout", "Timeout",
    "ECONNREFUSED",
    "exit code: 1", "exit code: 2",
]

# 排除这些 noise trace（纯运行日志不是碰壁）
NOISE_PATTERNS = [
    "token_count",
    "session_meta",
    "world_state",
    "event_msg",
]


def query_traces(days: int = 7) -> list[dict]:
    """查询 Memos DB 里最近 N 天的 traces

    返回 [{id, content, created_at, trace_type}, ...]
    """
    if not MEMOS_DB.exists():
        print(f"WARN: Memos DB 不存在: {MEMOS_DB}", file=sys.stderr)
        return []

    cutoff_dt = datetime.now() - timedelta(days=days)
    cutoff = int(cutoff_dt.timestamp())
    results = []

    try:
        conn = sqlite3.connect(str(MEMOS_DB))
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # 先看有哪些表
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cur.fetchall()]

        if "traces" in tables:
            # v2.1: 适配实际DB schema (ts=unix timestamp, user_text/agent_text/summary)
            cur.execute(
                "SELECT id, ts, user_text, agent_text, summary, "
                "tool_calls_json, error_signatures_json "
                "FROM traces WHERE ts > ? ORDER BY ts DESC LIMIT 100",
                (cutoff,),
            )
            for row in cur.fetchall():
                r = dict(row)
                # 兼容字段名
                r["content"] = (r.get("user_text") or "") + " " + (r.get("agent_text") or "")
                r["created_at"] = r.get("ts")
                r["trace_type"] = "turn"
                results.append(r)
        else:
            print(f"WARN: traces 表不存在，可用表: {tables}", file=sys.stderr)

        conn.close()
    except Exception as e:
        print(f"WARN: 查询 Memos DB 失败: {e}", file=sys.stderr)

    return results


def extract_candidates(traces: list[dict]) -> list[dict]:
    """从 traces 里提取碰壁经验候选

    返回 [{content_snippet, keywords_found, trace_id, created_at}, ...]
    """
    candidates = []

    for tr in traces:
        content = tr.get("content", "")
        if not content or len(content) < 50:
            continue

        # 排除 noise
        if any(pattern in content for pattern in NOISE_PATTERNS):
            continue

        # 找碰壁关键词
        found_keywords = [kw for kw in PAIN_KEYWORDS if kw in content]
        if not found_keywords:
            continue

        # 提取 snippet（碰壁点前后 200 字符）
        first_kw_pos = min(
            content.find(kw) for kw in found_keywords if kw in content
        )
        start = max(0, first_kw_pos - 100)
        end = min(len(content), first_kw_pos + 200)
        snippet = content[start:end].strip()

        candidates.append({
            "content_snippet": snippet,
            "keywords_found": found_keywords,
            "trace_id": tr.get("id", ""),
            "created_at": tr.get("created_at", ""),
        })

    return candidates


def generate_capsule_skeleton(candidate: dict) -> str:
    """生成胶囊骨架（用 distill_capsule.py 的模板格式）"""
    date_str = datetime.now().strftime("%Y-%m-%d")
    trace_id = candidate.get("trace_id", "")
    snippet = candidate["content_snippet"][:300]

    return f"""---
name: pending-{trace_id[:12] if trace_id else 'unknown'}
description: <从 Memos trace {trace_id[:20]} 提炼，待审核>
created: {date_str}
decayType: lesson
tags: [pending, auto-extracted]
---

## [pending] 从 Memos trace 提炼的碰壁经验（待审核）

- 触发: 碰到以下关键词: {', '.join(candidate['keywords_found'][:5])}
- 判断: <人工填写：这个碰壁值不值得存？>
- 行动: <人工填写：正确做法是什么？>
- 避坑: <人工填写：试过什么无效方案？>
  - 原始 snippet:
    {snippet}
- 详情->: memos:tr_{trace_id}

<!-- 自动生成于 {date_str}，来自 l2_promote.py。主人审核后手动 promote 或删除。 -->
"""


def write_candidates(candidates: list[dict], dry_run: bool = False) -> int:
    """把候选写入 pending/ 目录，返回写入数量"""
    if dry_run:
        for c in candidates:
            print(f"[DRY-RUN] trace={c['trace_id'][:20]} kws={c['keywords_found'][:3]}")
        return len(candidates)

    PENDING_DIR.mkdir(parents=True, exist_ok=True)
    count = 0
    for c in candidates:
        skeleton = generate_capsule_skeleton(c)
        fname = f"pending-{c['trace_id'][:12] if c['trace_id'] else 'unknown'}.md"
        fpath = PENDING_DIR / fname
        if fpath.exists():
            continue  # 已存在不覆盖
        fpath.write_text(skeleton, encoding="utf-8")
        count += 1

    return count


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="L2→L1 自动提炼：从 Memos traces 提取候选经验")
    parser.add_argument("--days", type=int, default=7, help="扫描最近 N 天 (默认 7)")
    parser.add_argument("--dry-run", action="store_true", help="只看不写")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)

    # 1. 查询 traces
    traces = query_traces(args.days)
    if not traces:
        msg = f"最近 {args.days} 天没有找到 Memos traces（DB 可能停摆）"
        if args.json:
            print(json.dumps({"candidates": [], "message": msg}, ensure_ascii=False))
        else:
            print(msg)
        return 0

    # 2. 提取候选
    candidates = extract_candidates(traces)

    # 3. 写入 pending/
    written = write_candidates(candidates, dry_run=args.dry_run)

    if args.json:
        print(json.dumps({
            "traces_scanned": len(traces),
            "candidates_found": len(candidates),
            "written": written,
            "dry_run": args.dry_run,
        }, ensure_ascii=False, indent=2))
    else:
        print(f"扫描 {len(traces)} 条 traces，找到 {len(candidates)} 个碰壁候选")
        if args.dry_run:
            print(f"[DRY-RUN] 未写入文件")
        else:
            print(f"写入 {written} 个候选到 {PENDING_DIR}/")
            if written > 0:
                print(f"\n主人审核流程：")
                print(f"  1. 浏览 {PENDING_DIR}/ 目录下的 .md 文件")
                print(f"  2. 填写「判断」「行动」「避坑」字段")
                print(f"  3. 跑 validate_capsule.py 校验格式")
                print(f"  4. 通过后用 l1_promote.py 提升到 memories/")

    return 0


if __name__ == "__main__":
    sys.exit(main())
