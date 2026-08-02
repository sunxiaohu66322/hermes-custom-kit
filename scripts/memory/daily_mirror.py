#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""daily_mirror.py — 按天日记双写(抄 OpenClaw mdMirror)

每次写胶囊后,顺手追加一行到当天的 md 文件,给主人一个"按日期翻记录"的入口。
主存储是 memories/*.md(胶囊本身),这个 daily md 是给人看的副本,丢了不影响主存储。
失败只 log 不回滚(抄 OpenClaw index.ts:1404-1406 的设计)。

写入路径: memories/daily/YYYY-MM-DD.md
格式:
    # 记忆日记 YYYY-MM-DD

    ## HH:MM [关键词] decayType
    - 一句话摘要(从胶囊的"判断"字段提取)

用法:
    from daily_mirror import append_to_daily
    append_to_daily("codex-sandbox-fix", "沙箱弹窗无限循环的修复方案", "derived")
"""
import sys
from datetime import datetime
from pathlib import Path

# daily 目录位置
# __file__ = /home/simon/.hermes\scripts\memory\daily_mirror.py
# parent = \scripts\memory, parent.parent = \scripts, parent.parent.parent = \.hermes
MEMORIES_DIR = Path(__file__).parent.parent.parent / "memories"
DAILY_DIR = MEMORIES_DIR / "daily"


def append_to_daily(keyword: str, summary: str, decay_type: str = "derived"):
    """追加一条记录到当天的 daily md

    参数:
        keyword: 胶囊关键词(如 "codex-sandbox-fix")
        summary: 一句话摘要(从胶囊"判断"字段提取)
        decay_type: 衰减类型(显示用,不参与计算)

    返回:
        True=成功, False=失败(失败只 log,不抛异常,抄 OpenClaw)
    """
    try:
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M")
        daily_file = DAILY_DIR / f"{date_str}.md"

        # 文件不存在则建头
        header = f"# 记忆日记 {date_str}\n\n"
        is_new = not daily_file.exists()

        # 追加一行
        line = f"## {time_str} [{keyword}] `{decay_type}`\n- {summary}\n\n"

        # 用 atomic_append(并发安全)
        from mem_lock import atomic_append
        if is_new:
            # 新文件:先写头再追加
            atomic_append(daily_file, header + line)
        else:
            atomic_append(daily_file, line)

        return True
    except Exception as e:
        # 失败只 log,不抛异常(抄 OpenClaw: mdMirror write failed 只 warn)
        print(f"WARN: daily_mirror 写入失败: {e}", file=sys.stderr)
        return False


def main():
    """命令行用法: 给 distill_capsule.py 调用

    python daily_mirror.py <关键词> <摘要> [decayType]
    """
    if len(sys.argv) < 3:
        print("用法: python daily_mirror.py <关键词> <摘要> [decayType]",
              file=sys.stderr)
        return 2
    keyword = sys.argv[1]
    summary = sys.argv[2]
    decay_type = sys.argv[3] if len(sys.argv) > 3 else "derived"

    ok = append_to_daily(keyword, summary, decay_type)
    if ok:
        print(f"OK: 已追加到 daily/{datetime.now().strftime('%Y-%m-%d')}.md")
        return 0
    else:
        print("FAIL: daily_mirror 写入失败(见上 warn)", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
