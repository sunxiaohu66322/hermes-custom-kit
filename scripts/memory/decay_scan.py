#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""decay_scan.py — 记忆胶囊衰减巡检(sentinel 挂载用)

扫所有胶囊,用 decay.py 算每条的 weight,标记 weight<0.2 的为"归档候选"。
不自动删,只生成报告(主人确认后才移到 memories/archive/)。

用法:
    python decay_scan.py              # 扫描 + 打印简报
    python decay_scan.py --report     # 扫描 + 写报告到 memories/decay-report-YYYY-MM-DD.md

挂载到 sentinel:每天凌晨 3 点跑一次 `python decay_scan.py --report`
"""
import sys
from datetime import date
from pathlib import Path

# 同目录导入
sys.path.insert(0, str(Path(__file__).parent))
from decay import scan_capsules, ARCHIVE_THRESHOLD, DECAY_PROFILES


# __file__ = /home/simon/.hermes\scripts\memory\decay_scan.py
# parent = \scripts\memory, parent.parent = \scripts, parent.parent.parent = \.hermes
MEMORIES_DIR = Path(__file__).parent.parent.parent / "memories"


def scan():
    """扫描所有胶囊,返回 (归档候选列表, 全部结果列表)"""
    results = scan_capsules(MEMORIES_DIR)
    archive_candidates = [r for r in results if r[3] < ARCHIVE_THRESHOLD]
    # 按 weight 升序(最该归档的在前)
    archive_candidates.sort(key=lambda x: x[3])
    return archive_candidates, results


def print_brief(archive_candidates, results):
    """打印简报到 stdout(给 sentinel 日志看)"""
    total = len(results)
    archived = len(archive_candidates)
    healthy = total - archived

    print(f"=== 衰减巡检 {date.today()} ===")
    print(f"总胶囊: {total}")
    print(f"健康: {healthy}")
    print(f"归档候选(weight<{ARCHIVE_THRESHOLD}): {archived}")
    print()

    if archive_candidates:
        print("归档候选清单(weight 升序,最该归档的在前):")
        print(f"{'weight':<8} {'类型':<12} {'创建':<12} {'文件'}")
        print("-" * 70)
        for path, created, dtype, weight, _ in archive_candidates:
            print(f"{weight:<8.3f} {dtype:<12} {created:<12} {path.name}")


def write_report(archive_candidates, results):
    """写完整报告到 memories/decay-report-YYYY-MM-DD.md"""
    report_path = MEMORIES_DIR / f"decay-report-{date.today()}.md"

    total = len(results)
    archived = len(archive_candidates)
    healthy = total - archived

    # 按类型统计
    type_stats = {}
    for _, _, dtype, weight, _ in results:
        if dtype not in type_stats:
            type_stats[dtype] = {"total": 0, "archived": 0}
        type_stats[dtype]["total"] += 1
        if weight < ARCHIVE_THRESHOLD:
            type_stats[dtype]["archived"] += 1

    # 按 weight 分桶
    buckets = {"🔴归档候选(<0.2)": 0, "⚠️半衰(0.2-0.5)": 0, "✅新鲜(>0.5)": 0}
    for _, _, _, weight, _ in results:
        if weight < 0.2:
            buckets["🔴归档候选(<0.2)"] += 1
        elif weight < 0.5:
            buckets["⚠️半衰(0.2-0.5)"] += 1
        else:
            buckets["✅新鲜(>0.5)"] += 1

    content = f"""---
name: decay-report-{date.today()}
description: 记忆胶囊衰减巡检报告
created: {date.today()}
tags: [memory, decay, 巡检, 报告]
---

# 衰减巡检报告 {date.today()}

## 概览

| 指标 | 数量 |
|------|------|
| 总胶囊 | {total} |
| 健康 | {healthy} |
| 归档候选(weight<{ARCHIVE_THRESHOLD}) | {archived} |

## 分桶统计

| 桶 | 数量 |
|------|------|
| {' | '.join(buckets.keys())} |
| {' | '.join(str(v) for v in buckets.values())} |

## 按类型统计

| 类型 | 总数 | 归档候选 | 说明 |
|------|------|---------|------|
"""
    for dtype, stats in sorted(type_stats.items()):
        desc = DECAY_PROFILES.get(dtype, {}).get("desc", "")
        content += f"| {dtype} | {stats['total']} | {stats['archived']} | {desc} |\n"

    if archive_candidates:
        content += f"""
## 归档候选清单(weight 升序)

> 这些胶囊 weight<{ARCHIVE_THRESHOLD},建议主人确认后移到 `memories/archive/`。
> 不自动删,只标记。

| weight | 类型 | 创建日期 | 文件 |
|--------|------|---------|------|
"""
        for path, created, dtype, weight, _ in archive_candidates:
            content += f"| {weight:.3f} | {dtype} | {created} | {path.name} |\n"

    content += f"""
## 处理建议

1. **归档候选**: 确认后执行 `mv memories/<文件> memories/archive/`(已确认 archive 目录存在)
2. **半衰中**: 关注但不处理,等下次巡检
3. **新鲜**: 正常使用

## 衰减参数参考

| 类型 | midpointDays | k | baseWeight | quality | 说明 |
|------|-------------|-------|-----------|---------|------|
"""
    for dtype, p in DECAY_PROFILES.items():
        content += f"| {dtype} | {p['midpointDays']} | {p['k']} | {p['baseWeight']} | {p['quality']} | {p['desc']} |\n"

    # 原子写
    from mem_lock import atomic_write
    atomic_write(report_path, content)
    return report_path


def main():
    archive_candidates, results = scan()

    if "--report" in sys.argv:
        report_path = write_report(archive_candidates, results)
        print_brief(archive_candidates, results)
        print(f"\n报告已写: {report_path}")
    else:
        print_brief(archive_candidates, results)

    # 退出码:有归档候选返回 1(让 sentinel 知道有事),否则 0
    return 1 if archive_candidates else 0


if __name__ == "__main__":
    sys.exit(main())
