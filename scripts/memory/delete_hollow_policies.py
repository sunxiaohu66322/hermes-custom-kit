# -*- coding: utf-8 -*-
"""
删除 L3 policies 中的空洞条目

安全措施:
1. 复用 l3_scan.py 的 is_hollow() 规则,确保删除范围跟 dry-run 完全一致
2. 事务保护(BEGIN/COMMIT/ROLLBACK)
3. 删除前 SELECT 计数,删除后验证数量
4. 数量不匹配自动 ROLLBACK
5. 删除成功后再 VACUUM 一次
6. 全程打印进度,出错能查
"""
import sqlite3
import os
import sys
from pathlib import Path

DB_PATH = r"/home/simon/.hermes\memos-plugin\data\memos.db"

# 空洞关键词 (跟 l3_scan.py 完全一致)
EMPTY_KEYWORDS = ["测试", "这只是", "项目要求的", "类似需求", "之前的测试",
                  "测试数据", "placeholder", "TODO", "todo", "占位", "示例"]


def is_hollow(trigger: str, procedure: str) -> bool:
    """跟 l3_scan.py 的 is_hollow 完全一致"""
    t = (trigger or "").strip()
    p = (procedure or "").strip()

    # 1. 字段过短
    if len(t) < 10:
        return True
    if len(p) < 20:
        return True

    # 2. 空洞关键词
    for kw in EMPTY_KEYWORDS:
        if kw in t or kw in p:
            return True

    # 3. trigger 和 procedure 完全相同 (复读)
    if t and t == p:
        return True

    # 4. procedure 是 trigger 的复读 (互相包含且都非空)
    if t and p and (t in p or p in t) and t != p:
        if len(t) >= 15 and len(p) >= 15:
            return True

    return False


def main():
    print("=" * 60)
    print("L3 policies 空洞条目删除脚本")
    print("=" * 60)
    print(f"数据库: {DB_PATH}")
    print(f"快照备份: I:\\.hermes\\snapshots\\20260628_020010_step1_before")
    print()

    # 第一步:只读扫描,找出空洞 id 列表
    print("[1/5] 扫描空洞条目(只读模式)...")
    uri = f"file:{DB_PATH}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM policies")
    total = cur.fetchone()[0]
    print(f"  总条数: {total}")

    cur.execute("SELECT id, trigger, procedure FROM policies ORDER BY id")
    rows = cur.fetchall()

    hollow_ids = []
    for r in rows:
        d = dict(r)
        pid = d.get("id")
        trigger = d.get("trigger") or ""
        procedure = d.get("procedure") or ""
        if is_hollow(str(trigger), str(procedure)):
            hollow_ids.append(pid)

    hollow_count = len(hollow_ids)
    keep_count = total - hollow_count
    print(f"  空洞条数: {hollow_count}")
    print(f"  保留条数: {keep_count}")
    conn.close()

    if hollow_count == 0:
        print("\n没有空洞条目,无需删除。")
        return

    # 第二步:切到写模式,事务删除
    print(f"\n[2/5] 删除 {hollow_count} 条(事务保护)...")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    try:
        cur.execute("BEGIN TRANSACTION")
        # 分批删除,避免单条 SQL 太长
        batch_size = 50
        deleted_total = 0
        for i in range(0, len(hollow_ids), batch_size):
            batch = hollow_ids[i:i + batch_size]
            placeholders = ",".join(["?"] * len(batch))
            cur.execute(
                f"DELETE FROM policies WHERE id IN ({placeholders})",
                batch
            )
            deleted_total += cur.rowcount
        print(f"  DELETE 影响 {deleted_total} 行")

        if deleted_total != hollow_count:
            print(f"  ❌ 数量不匹配!预期 {hollow_count},实际 {deleted_total}")
            conn.rollback()
            print(f"  已 ROLLBACK,数据未变")
            conn.close()
            return

        # 第三步:验证剩余数量
        print(f"\n[3/5] 验证剩余数量...")
        cur.execute("SELECT COUNT(*) FROM policies")
        remaining = cur.fetchone()[0]
        expected = total - hollow_count
        if remaining != expected:
            print(f"  ❌ 验证失败!预期剩 {expected},实际剩 {remaining}")
            conn.rollback()
            print(f"  已 ROLLBACK,数据未变")
            conn.close()
            return

        print(f"  ✅ 验证通过:剩余 {remaining} 条(预期 {expected})")
        conn.commit()
        print(f"  ✅ 已 COMMIT,删除生效")
    except Exception as e:
        conn.rollback()
        print(f"  ❌ 出错,已 ROLLBACK: {e}")
        conn.close()
        return

    conn.close()

    # 第四步:VACUUM
    print(f"\n[4/5] VACUUM 优化...")
    before_size = os.path.getsize(DB_PATH)
    print(f"  VACUUM 前: {before_size / 1024 / 1024:.2f} MB")

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("VACUUM")
        print(f"  ✅ VACUUM 成功")
    except Exception as e:
        print(f"  ❌ VACUUM 失败: {e}")
    conn.close()

    after_size = os.path.getsize(DB_PATH)
    recycled = (before_size - after_size) / 1024 / 1024
    print(f"  VACUUM 后: {after_size / 1024 / 1024:.2f} MB")
    print(f"  回收: {recycled:.2f} MB")

    # 第五步:最终验证
    print(f"\n[5/5] 最终验证...")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM policies")
    final_count = cur.fetchone()[0]
    conn.close()

    print()
    print("=" * 60)
    print("删除完成!")
    print("=" * 60)
    print(f"  删除前 policies 条数: {total}")
    print(f"  删除条数: {hollow_count}")
    print(f"  剩余条数: {final_count}")
    print(f"  删除前 db 大小: 103.09 MB(上次 VACUUM 后)")
    print(f"  删除后 db 大小: {after_size / 1024 / 1024:.2f} MB")
    print(f"  本次回收: {recycled:.2f} MB")
    print()
    print("如需恢复,执行:")
    print(f'  python I:\\.hermes\\scripts\\memory\\rollback.py --snapshot 20260628_020010_step1_before')


if __name__ == "__main__":
    main()
