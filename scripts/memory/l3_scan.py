# -*- coding: utf-8 -*-
"""
L3 policies 空洞扫描脚本 (dry-run, 只读)

只 SELECT,不 DELETE。
扫描规则:
  - trigger 空 或 长度 < 10
  - procedure 空 或 长度 < 20
  - 内容包含 "测试" "这只是" "项目要求的" "类似需求" 等无意义词
  - trigger 和 procedure 完全相同 (复读)
  - procedure 是 trigger 的复读 (procedure.endswith(trigger) 或反过来)
"""
import sqlite3
import os
from pathlib import Path

DB_PATH = r"/home/simon/.hermes\memos-plugin\data\memos.db"
REPORT_PATH = r"/home/simon/.hermes\scripts\memory\l3_gc_dryrun_report.md"

# 空洞关键词 (命中任一即标记)
EMPTY_KEYWORDS = ["测试", "这只是", "项目要求的", "类似需求", "之前的测试",
                  "测试数据", "placeholder", "TODO", "todo", "占位", "示例"]


def is_hollow(trigger: str, procedure: str) -> tuple:
    """返回 (是否空洞, 理由)"""
    t = (trigger or "").strip()
    p = (procedure or "").strip()
    reasons = []

    # 1. 字段过短
    if len(t) < 10:
        reasons.append(f"trigger过短({len(t)}字符)")
    if len(p) < 20:
        reasons.append(f"procedure过短({len(p)}字符)")

    # 2. 空洞关键词
    for kw in EMPTY_KEYWORDS:
        if kw in t or kw in p:
            reasons.append(f"含空洞词'{kw}'")
            break

    # 3. trigger 和 procedure 完全相同 (复读)
    if t and t == p:
        reasons.append("trigger=procedure(完全复读)")

    # 4. procedure 是 trigger 的复读 (互相包含且都非空)
    if t and p and (t in p or p in t) and t != p:
        # 只在长度都过得去才算 (避免短 trigger 误伤)
        if len(t) >= 15 and len(p) >= 15:
            reasons.append("trigger与procedure高度重复")

    return (len(reasons) > 0, "; ".join(reasons) if reasons else "")


def truncate(s: str, n: int = 60) -> str:
    s = (s or "").strip().replace("\n", " ").replace("\r", "")
    if len(s) > n:
        return s[:n] + "..."
    return s


def main():
    # 只读模式
    uri = f"file:{DB_PATH}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 表结构
    cur.execute("SELECT sql FROM sqlite_master WHERE name='policies'")
    schema_row = cur.fetchone()
    schema_sql = schema_row[0] if schema_row else "(未找到 policies 表)"

    # 列名
    cur.execute("PRAGMA table_info(policies)")
    cols_info = cur.fetchall()
    col_names = [r[1] for r in cols_info]

    # 总数
    cur.execute("SELECT COUNT(*) FROM policies")
    total = cur.fetchone()[0]

    # 全部拉出来
    cur.execute("SELECT * FROM policies ORDER BY id")
    rows = cur.fetchall()

    delete_candidates = []
    keep_list = []

    for r in rows:
        d = dict(r)
        # 兼容字段名:trigger/trigger_pattern/condition 等
        trigger = d.get("trigger") or d.get("trigger_pattern") or d.get("condition") or ""
        procedure = d.get("procedure") or d.get("action") or d.get("policy_text") or ""
        pid = d.get("id")
        hollow, reason = is_hollow(str(trigger), str(procedure))
        if hollow:
            delete_candidates.append({
                "id": pid,
                "trigger": truncate(str(trigger)),
                "procedure": truncate(str(procedure)),
                "reason": reason,
            })
        else:
            keep_list.append({
                "id": pid,
                "trigger": truncate(str(trigger)),
            })

    conn.close()

    # 写报告
    lines = []
    lines.append("# L3 policies 空洞扫描报告 (dry-run, 只读)")
    lines.append("")
    lines.append("> 本报告由 l3_scan.py 自动生成,仅 SELECT 未 DELETE。")
    lines.append("")
    lines.append("## 1. 表结构")
    lines.append("")
    lines.append("```sql")
    lines.append(schema_sql)
    lines.append("```")
    lines.append("")
    lines.append(f"列名: {', '.join(col_names)}")
    lines.append("")
    lines.append("## 2. 统计")
    lines.append("")
    lines.append(f"- 总条数: **{total}**")
    lines.append(f"- 删除候选: **{len(delete_candidates)}**")
    lines.append(f"- 保留: **{len(keep_list)}**")
    hollow_rate = (len(delete_candidates) / total * 100) if total else 0
    lines.append(f"- 空洞率: **{hollow_rate:.1f}%**")
    lines.append("")
    lines.append("## 3. 删除候选列表")
    lines.append("")
    if delete_candidates:
        lines.append("| id | trigger 摘要 | procedure 摘要 | 删除理由 |")
        lines.append("|----|------------|--------------|---------|")
        for c in delete_candidates:
            lines.append(f"| {c['id']} | {c['trigger']} | {c['procedure']} | {c['reason']} |")
    else:
        lines.append("(无删除候选)")
    lines.append("")
    lines.append("## 4. 保留列表")
    lines.append("")
    if keep_list:
        lines.append("| id | trigger 摘要 |")
        lines.append("|----|------------|")
        for k in keep_list:
            lines.append(f"| {k['id']} | {k['trigger']} |")
    else:
        lines.append("(无保留条目)")
    lines.append("")
    lines.append("---")
    lines.append(f"扫描完成时间: 见文件修改时间")
    lines.append("")

    Path(REPORT_PATH).parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    # 控制台简报
    print(f"扫描完成: 总{total} / 删除候选{len(delete_candidates)} / 保留{len(keep_list)} / 空洞率{hollow_rate:.1f}%")
    print(f"报告已写入: {REPORT_PATH}")


if __name__ == "__main__":
    main()
