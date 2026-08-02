#!/usr/bin/env python3
"""weekly_error_stats.py — 每周错误统计脚本。

每周一早上8点由 hermes cron 调用，扫描 ERRORS.md，统计：
1. 本周新增错误数量
2. 最常犯的错误Top5（按签名hash分组计数）
3. 错误趋势（比上周多还是少）
4. 涉及哪些工具最常报错

报告输出到 /home/simon/.hermes/memories/weekly-error-stats-YYYY-MM-DD.md

ERRORS.md 格式（由 error-deep-memory 插件生成）：
  ## 2026-06-28 22:54:32 session=xxx completed=True interrupted=False
  捕获到 N 个工具错误信号：

  1. **[tool=xxx src=xxx (×N)]**
     - 签名: `xxx`
     - 原文摘要: xxx
     - hash: `xxx`
  ---

退出码: 0=成功, 1=致命错误
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ERRORS_MD_PATH = Path.home() / ".hermes" / ".learnings" / "ERRORS.md"
REPORT_DIR = Path.home() / ".hermes" / "memories"


def parse_errors_md(path: Path) -> list:
    """解析 ERRORS.md，返回错误列表。

    每条错误 dict 含: timestamp, tool, source, hit_count, hash, signature, raw_excerpt
    """
    if not path.exists():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except Exception as exc:
        print(f"[weekly-error-stats] 读取 ERRORS.md 失败: {exc}", file=sys.stderr)
        return []
    errors = []

    # 按 ## 分割成块（第一块是 ## 之前的内容，通常是空行）
    blocks = re.split(r"^## ", text, flags=re.MULTILINE)

    for block in blocks[1:]:
        lines = block.strip().split("\n")
        if not lines:
            continue

        # 第一行: 2026-06-28 22:54:32 session=xxx completed=True interrupted=False
        header = lines[0]
        m = re.match(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", header)
        if not m:
            continue
        try:
            ts = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue

        # 解析每条错误条目
        current_entry = None
        for line in lines[1:]:
            # 新错误条目: 1. **[tool=terminal src=tool_error (×2)]**
            entry_m = re.match(
                r"\d+\.\s+\*\*\[tool=(.+?)\s+src=(\w+)(?:\s+\(×(\d+)\))?\]\*\*",
                line,
            )
            if entry_m:
                if current_entry:
                    errors.append(current_entry)
                current_entry = {
                    "timestamp": ts,
                    "tool": entry_m.group(1).strip(),
                    "source": entry_m.group(2).strip(),
                    "hit_count": int(entry_m.group(3)) if entry_m.group(3) else 1,
                    "hash": "",
                    "signature": "",
                    "raw_excerpt": "",
                }
            elif current_entry:
                sig_m = re.match(r"\s*-\s*签名:\s*`(.+?)`", line)
                if sig_m:
                    current_entry["signature"] = sig_m.group(1)
                    continue
                hash_m = re.match(r"\s*-\s*hash:\s*`(.+?)`", line)
                if hash_m:
                    current_entry["hash"] = hash_m.group(1)
                    continue
                excerpt_m = re.match(r"\s*-\s*原文摘要:\s*(.+)", line)
                if excerpt_m:
                    current_entry["raw_excerpt"] = excerpt_m.group(1)
                    continue

        if current_entry:
            errors.append(current_entry)

    return errors


def get_week_range(dt):
    """获取 dt 所在周的周一00:00 和 下周一00:00（开区间结束）。

    周一为一周的第一天（ISO标准）。
    返回 (week_start, week_end_exclusive)
    """
    monday = dt - timedelta(days=dt.weekday())
    monday_start = monday.replace(hour=0, minute=0, second=0, microsecond=0)
    next_monday = monday_start + timedelta(days=7)
    return monday_start, next_monday


def generate_report(errors, report_date):
    """生成周报 markdown。"""
    this_week_start, this_week_end_excl = get_week_range(report_date)
    last_week_start = this_week_start - timedelta(days=7)
    last_week_end_excl = this_week_start

    # 筛选本周和上周的错误（用半开区间，避免边界重复）
    this_week_errors = [
        e for e in errors
        if this_week_start <= e["timestamp"] < this_week_end_excl
    ]
    last_week_errors = [
        e for e in errors
        if last_week_start <= e["timestamp"] < last_week_end_excl
    ]

    this_count = len(this_week_errors)
    last_count = len(last_week_errors)

    # Top5 最常犯的错误（按hash分组计数）
    hash_counter = Counter(e["hash"] for e in this_week_errors if e["hash"])
    top5_hashes = hash_counter.most_common(5)

    # 工具报错统计
    tool_counter = Counter(e["tool"] for e in this_week_errors)
    top_tools = tool_counter.most_common()

    # 趋势对比
    if last_count == 0:
        if this_count == 0:
            trend = "本周和上周均无错误数据"
        else:
            trend = f"上周无数据，本周新增 {this_count} 条（首次统计）"
        diff = this_count
    else:
        diff = this_count - last_count
        pct = (diff / last_count) * 100
        if diff > 0:
            trend = f"比上周多 {diff} 条（+{pct:.0f}%）⚠️ 错误在增加"
        elif diff < 0:
            trend = f"比上周少 {abs(diff)} 条（{pct:.0f}%）✅ 错误在减少"
        else:
            trend = "与上周持平"

    # 来源统计（tool_error vs tool_output）
    source_counter = Counter(e["source"] for e in this_week_errors)

    lines = [
        f"# 每周错误统计报告 — {report_date.strftime('%Y-%m-%d')}",
        "",
        f"**统计周期**: {this_week_start.strftime('%Y-%m-%d')} ~ "
        f"{(this_week_end_excl - timedelta(seconds=1)).strftime('%Y-%m-%d')}",
        f"**生成时间**: {report_date.strftime('%Y-%m-%d %H:%M:%S')}",
        f"**数据来源**: `{ERRORS_MD_PATH}`",
        f"**历史错误总数**: {len(errors)} 条",
        "",
        "## 📊 核心指标",
        "",
        f"- 本周新增错误: **{this_count}** 条",
        f"- 上周错误: {last_count} 条",
        f"- 趋势: {trend}",
        f"- 错误来源分布: "
        + ", ".join(f"{src}={cnt}" for src, cnt in source_counter.most_common())
        if source_counter else "- 错误来源分布: 无",
        "",
        "## 🔥 Top 5 最常犯的错误",
        "",
    ]

    if top5_hashes:
        for i, (h, cnt) in enumerate(top5_hashes, 1):
            # 找到该hash的第一条错误作为样本
            sample = next((e for e in this_week_errors if e["hash"] == h), None)
            if sample:
                lines.append(f"{i}. **hash=`{h}`** (出现 {cnt} 次)")
                lines.append(f"   - 工具: `{sample['tool']}`")
                lines.append(f"   - 来源: {sample['source']}")
                sig = sample["signature"][:120] if sample["signature"] else "(无签名)"
                lines.append(f"   - 签名: `{sig}`")
                lines.append("")
    else:
        lines.append("本周无错误记录 🎉")
        lines.append("")

    lines.extend([
        "## 🛠️ 工具报错统计",
        "",
    ])

    if top_tools:
        lines.append("| 工具名 | 报错次数 |")
        lines.append("|--------|----------|")
        for tool, cnt in top_tools:
            lines.append(f"| {tool} | {cnt} |")
        lines.append("")
    else:
        lines.append("本周无工具报错记录")
        lines.append("")

    lines.extend([
        "## 📝 详细错误清单",
        "",
    ])

    if this_week_errors:
        for i, e in enumerate(this_week_errors, 1):
            ts_str = e["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
            lines.append(
                f"{i}. [{ts_str}] `{e['tool']}` "
                f"({e['source']}, ×{e['hit_count']})"
            )
            lines.append(f"   - hash: `{e['hash']}`")
            if e["signature"]:
                lines.append(f"   - 签名: `{e['signature'][:150]}`")
            lines.append("")
    else:
        lines.append("本周无错误记录")
        lines.append("")

    lines.extend([
        "---",
        "",
        "*本报告由 weekly_error_stats.py 自动生成*",
    ])

    return "\n".join(lines)


def main():
    """主函数。返回 0=成功, 1=致命错误。"""
    report_date = datetime.now()

    # 解析错误
    errors = parse_errors_md(ERRORS_MD_PATH)

    # 生成报告
    try:
        report = generate_report(errors, report_date)
    except Exception as exc:
        print(f"[weekly-error-stats] 生成报告失败: {exc}", file=sys.stderr)
        return 1

    # 输出到文件
    try:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        report_file = REPORT_DIR / (
            f"weekly-error-stats-{report_date.strftime('%Y-%m-%d')}.md"
        )
        report_file.write_text(report, encoding="utf-8")
    except Exception as exc:
        print(f"[weekly-error-stats] 写入报告文件失败: {exc}", file=sys.stderr)
        return 1

    # 打印到stdout（cron 会捕获）
    print(report)
    print(
        f"\n[weekly-error-stats] 报告已写入: {report_file}",
        file=sys.stderr,
    )
    print(
        f"[weekly-error-stats] 共解析 {len(errors)} 条历史错误",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
